import logging
from sqlalchemy import select
from app.db import SessionLocal, Chunk, Document
from app.llm import ollama

logger = logging.getLogger("lenny.retrieval")


def retrieve(query: str, top_k: int = 5) -> list[dict]:
    vector = ollama.embed(query)
    db = SessionLocal()
    try:
        distance = Chunk.embedding.cosine_distance(vector).label("distance")
        rows = db.execute(
            select(Chunk, Document, distance)
            .join(Document, Document.id == Chunk.document_id)
            .order_by(distance)
            .limit(top_k)
        ).all()
        results = [
            {
                "chunk_id": c.id,
                "document_id": d.id,
                "title": d.title,
                "source_type": d.source_type,
                "source_url": d.source_url,
                "content": c.content,
                "distance": round(float(dist), 4),
            }
            for c, d, dist in rows
        ]
        logger.info("retrieval_complete top_k=%s results=%s", top_k, len(results))
        return results
    finally:
        db.close()
