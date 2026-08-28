import re
import subprocess
from pathlib import Path

from app.config import settings
from app.db import init_db, SessionLocal, Document, Chunk
from app.llm import ollama


# ============================================================
# CONFIG
# ============================================================

DATA_DIR = Path("data/lenny")


# ============================================================
# CLONE / UPDATE KNOWLEDGE-BASE REPOSITORY
# ============================================================

def clone_or_update():
    """
    Verify that the existing Lenny knowledge-base directory is available.

    The Docker image already contains the transcript files, so ingestion
    does not depend on git being installed inside the container.
    """

    if not DATA_DIR.exists():
        raise FileNotFoundError(
            f"Lenny knowledge base not found at: {DATA_DIR}"
        )

    files = list(DATA_DIR.rglob("*.md"))

    if not files:
        raise FileNotFoundError(
            f"No Markdown transcript files found in: {DATA_DIR}"
        )

    print(
        f"Knowledge-base repository available: {DATA_DIR}"
    )

    print(
        f"Found {len(files)} Markdown transcript files."
    )

    print(
        "Skipping git update because the knowledge base "
        "is already available inside the container."
    )


# ============================================================
# TEXT CHUNKING
# ============================================================

def chunks(
    text: str,
    size: int,
    overlap: int,
) -> list[str]:
    """
    Split transcript text into overlapping chunks.
    """

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    ).strip()

    if not text:
        return []

    if overlap >= size:
        raise ValueError(
            "chunk_overlap must be smaller than chunk_size"
        )

    result = []

    start = 0

    while start < len(text):

        end = min(
            len(text),
            start + size,
        )

        part = text[start:end].strip()

        if part:
            result.append(part)

        if end >= len(text):
            break

        start = max(
            0,
            end - overlap,
        )

    return result


# ============================================================
# SOURCE URL
# ============================================================

def build_source_url(relative_path: str) -> str:
    """
    Build the public GitHub URL for an ingested transcript.
    """

    relative_path = relative_path.replace(
        "\\",
        "/",
    )

    return (
        "https://github.com/"
        "LennysNewsletter/"
        "lennys-newsletterpodcastdata/"
        "blob/main/"
        f"{relative_path}"
    )


# ============================================================
# DOCUMENT METADATA
# ============================================================

def document_metadata(path: Path):
    """
    Extract document metadata from the transcript path.
    """

    relative_path = str(
        path.relative_to(DATA_DIR)
    ).replace("\\", "/")

    document_id = relative_path.replace(
        "/",
        "_",
    )

    title = (
        path.stem
        .replace("-", " ")
        .replace("_", " ")
        .strip()
        .title()
    )

    if "podcast" in relative_path.lower():
        source_type = "podcast"
    else:
        source_type = "newsletter"

    source_url = build_source_url(
        relative_path
    )

    return (
        document_id,
        title,
        source_type,
        source_url,
        relative_path,
    )


# ============================================================
# INGEST ONE DOCUMENT
# ============================================================

def ingest_document(
    db,
    path: Path,
):
    """
    Insert/update one transcript and rebuild its chunks.
    """

    (
        document_id,
        title,
        source_type,
        source_url,
        relative_path,
    ) = document_metadata(path)

    print(
        f"\nProcessing: {relative_path}"
    )

    text = path.read_text(
        encoding="utf-8",
        errors="ignore",
    )

    text = text.strip()

    if not text:

        print(
            f"Skipping empty file: {relative_path}"
        )

        return

    # --------------------------------------------------------
    # Find existing document
    # --------------------------------------------------------

    document = db.get(
        Document,
        document_id,
    )

    if document is None:

        document = Document(
            id=document_id,
            title=title,
            source_type=source_type,
            source_url=source_url,
            metadata_json={
                "path": relative_path,
            },
        )

        db.add(document)

        db.flush()

        print("Created new document.")

    else:

        # ----------------------------------------------------
        # IMPORTANT:
        # Refresh metadata even when document already exists.
        # ----------------------------------------------------

        document.title = title
        document.source_type = source_type
        document.source_url = source_url

        metadata = (
            document.metadata_json
            if isinstance(
                document.metadata_json,
                dict,
            )
            else {}
        )

        metadata["path"] = relative_path

        document.metadata_json = metadata

        # ----------------------------------------------------
        # Delete old chunks.
        #
        # The transcript may have changed, so old embeddings
        # must not remain in the database.
        # ----------------------------------------------------

        document.chunks.clear()

        db.flush()

        print(
            "Updated existing document and "
            "cleared old chunks."
        )

    # --------------------------------------------------------
    # Create new chunks
    # --------------------------------------------------------

    document_chunks = chunks(
        text,
        settings.chunk_size,
        settings.chunk_overlap,
    )

    print(
        f"Creating {len(document_chunks)} chunks..."
    )

    for index, content in enumerate(
        document_chunks
    ):

        print(
            f"  Embedding chunk "
            f"{index + 1}/{len(document_chunks)}..."
        )

        vector = ollama.embed(
            content
        )

        db.add(
            Chunk(
                document_id=document_id,
                content=content,
                chunk_index=index,
                embedding=vector,
            )
        )

    # --------------------------------------------------------
    # Commit this document
    # --------------------------------------------------------

    db.commit()

    print(
        f"✓ Ingested: {relative_path}"
    )

    print(
        f"  Source URL: {source_url}"
    )


# ============================================================
# MAIN INGESTION
# ============================================================

def main():

    print("=" * 70)
    print("LENNY GROWTH ASSISTANT — KNOWLEDGE BASE INGESTION")
    print("=" * 70)

    # --------------------------------------------------------
    # Initialize PostgreSQL + pgvector
    # --------------------------------------------------------

    print("\nInitializing database...")

    init_db()

    print("Database ready.")

    # --------------------------------------------------------
    # Clone/update transcript repository
    # --------------------------------------------------------

    clone_or_update()

    # --------------------------------------------------------
    # Open database session
    # --------------------------------------------------------

    db = SessionLocal()

    processed = 0
    skipped = 0
    failed = 0

    try:

        # ----------------------------------------------------
        # Find Markdown transcripts
        # ----------------------------------------------------

        files = sorted(
            DATA_DIR.rglob("*.md")
        )

        print(
            f"\nFound {len(files)} Markdown files."
        )

        # ----------------------------------------------------
        # Process every transcript
        # ----------------------------------------------------

        for path in files:

            # Skip repository documentation.
            if path.name.lower() in {
                "readme.md",
                "license.md",
            }:

                skipped += 1

                continue

            try:

                ingest_document(
                    db,
                    path,
                )

                processed += 1

            except Exception as exc:

                failed += 1

                print(
                    f"\n✗ Failed to ingest "
                    f"{path}: "
                    f"{type(exc).__name__}: {exc}"
                )

                # Roll back only this failed transaction.
                db.rollback()

    finally:

        db.close()

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("INGESTION COMPLETE")
    print("=" * 70)

    print(
        f"Processed : {processed}"
    )

    print(
        f"Skipped   : {skipped}"
    )

    print(
        f"Failed    : {failed}"
    )

    print("=" * 70)

    if failed:
        raise RuntimeError(
            f"Ingestion completed with {failed} failed file(s)."
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()