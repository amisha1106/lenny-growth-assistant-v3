import logging
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.config import settings
from app.db import init_db, SessionLocal, Session, Message
from app.retrieval import retrieve
from app.agent import answer
from app.artifacts import ship30, artifact, sanitize_html


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger("lenny")

app = FastAPI(
    title="The Lenny Growth Assistant",
    version="1.0.0",
)


# ============================================================
# REQUEST MODELS
# ============================================================

class ChatRequest(BaseModel):
    session_id: str = Field(
        min_length=8,
        max_length=64,
    )

    message: str = Field(
        min_length=1,
        max_length=10000,
    )


class ArtifactRequest(BaseModel):
    session_id: str

    prompt: str = Field(
        min_length=1,
        max_length=5000,
    )

    kind: str = Field(
        pattern="^(markdown|html)$",
    )


# ============================================================
# SOURCE RESPONSE NORMALIZATION
# ============================================================

def _public_sources(sources: list[dict]) -> list[dict]:
    """
    Convert internal retrieval records into the public API format.

    The database/retrieval layer stores the source URL as
    `source_url`.

    The frontend receives the normalized field `url`.
    """

    return [
        {
            "chunk_id": source.get("chunk_id"),
            "document_id": source.get("document_id"),
            "title": source.get("title"),
            "source_type": source.get("source_type"),
            "url": source.get("source_url"),
            "content": source.get("content"),
            "distance": source.get("distance"),
        }
        for source in sources
    ]


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
def startup():
    init_db()


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    db_ok = True

    try:
        with SessionLocal() as db:
            db.execute(select(1))

    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_ok,
        "provider": settings.llm_provider,
    }


# ============================================================
# FRONTEND
# ============================================================

@app.get("/")
def index():
    return FileResponse("static/index.html")


# ============================================================
# SESSION MANAGEMENT
# ============================================================

@app.post("/api/sessions")
def create_session():

    sid = uuid.uuid4().hex

    with SessionLocal() as db:

        db.add(
            Session(
                id=sid,
                user_metadata={
                    "source": "web"
                },
            )
        )

        db.commit()

    return {
        "session_id": sid
    }


@app.get("/api/sessions/{session_id}/messages")
def messages(session_id: str):

    with SessionLocal() as db:

        rows = (
            db.execute(
                select(Message)
                .where(
                    Message.session_id == session_id
                )
                .order_by(Message.created_at)
            )
            .scalars()
            .all()
        )

        return [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in rows
        ]


# ============================================================
# CHAT
# ============================================================

@app.post("/api/chat")
def chat(req: ChatRequest):

    # --------------------------------------------------------
    # Validate session and collect conversation history
    # --------------------------------------------------------

    with SessionLocal() as db:

        session = db.get(
            Session,
            req.session_id,
        )

        if not session:
            raise HTTPException(
                404,
                "Session not found",
            )

        history = [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in session.messages
        ]

        # Store user message
        db.add(
            Message(
                session_id=req.session_id,
                role="user",
                content=req.message,
            )
        )

        db.commit()

    # --------------------------------------------------------
    # Retrieval + answer generation
    # --------------------------------------------------------

    try:

        sources = retrieve(
            req.message,
            settings.top_k,
        )

        if not sources:

            response = (
                "I couldn't find enough support for that "
                "in the available Lenny transcript "
                "knowledge base."
            )

        else:

            response = answer(
                req.message,
                history,
                sources,
            )

        # ----------------------------------------------------
        # Store assistant response
        # ----------------------------------------------------

        with SessionLocal() as db:

            db.add(
                Message(
                    session_id=req.session_id,
                    role="assistant",
                    content=response,
                )
            )

            db.commit()

        # ----------------------------------------------------
        # Return normalized sources
        # ----------------------------------------------------

        return {
            "answer": response,
            "sources": _public_sources(sources),
            "provider": settings.llm_provider,
        }

    except Exception as exc:

        logger.exception("chat_failed")

        raise HTTPException(
            503,
            f"Assistant unavailable: {type(exc).__name__}",
        ) from exc


# ============================================================
# SHIP 30 FOR 30
# ============================================================

@app.post("/api/ship30")
def ship30_endpoint(req: ChatRequest):

    sources = retrieve(
        req.message,
        settings.top_k,
    )

    if not sources:

        raise HTTPException(
            422,
            "No supporting transcript material found",
        )

    grounded = answer(
        req.message,
        [],
        sources,
    )

    content = ship30(
        req.message,
        grounded,
        sources,
    )

    return {
        "content": content,
        "sources": _public_sources(sources),
    }


# ============================================================
# ARTIFACT GENERATION
# ============================================================

@app.post("/api/artifacts")
def artifact_endpoint(req: ArtifactRequest):

    sources = retrieve(
        req.prompt,
        settings.top_k,
    )

    if not sources:

        raise HTTPException(
            422,
            "No supporting transcript material found",
        )

    content = artifact(
        req.prompt,
        sources,
        req.kind,
    )

    # Sanitize generated HTML before returning it.
    if req.kind == "html":

        content = sanitize_html(
            content
        )

    return {
        "kind": req.kind,
        "content": content,
        "sources": _public_sources(sources),
    }