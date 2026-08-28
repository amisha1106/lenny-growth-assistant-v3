import logging
from app.llm import generate

logger = logging.getLogger("lenny.agent")

SYSTEM = """You are The Lenny Growth Assistant.
Answer product-management and growth questions strictly from the supplied Lenny transcript excerpts.
Do not use outside knowledge.
If the excerpts do not support an answer, say so clearly.
When making a claim, cite the source using [S1], [S2], etc.
Do not invent quotes or source details.
Keep answers concise."""


def grounded_prompt(question: str, history: list[dict], sources: list[dict]) -> str:
    source_parts = []

    for i, s in enumerate(sources):
        content = s["content"][:1500]
        source_parts.append(
            f"[S{i + 1}] {s['title']} ({s['source_type']})\n{content}"
        )

    source_text = "\n\n".join(source_parts)

    history_text = "\n".join(
        f"{m['role']}: {m['content'][:500]}"
        for m in history[-2:]
    )

    return (
        f"{SYSTEM}\n\n"
        f"Conversation history:\n{history_text or '(none)'}\n\n"
        f"Current question:\n{question}\n\n"
        f"Transcript excerpts:\n{source_text}\n\n"
        "Answer in 3-5 concise bullet points when appropriate. "
        "Use [S1], [S2], etc. for supporting sources."
    )


def answer(question: str, history: list[dict], sources: list[dict]) -> str:
    return generate(grounded_prompt(question, history, sources))
