import asyncio
import logging
import httpx
from app.config import settings

logger = logging.getLogger("lenny.llm")


class OllamaClient:
    def __init__(self) -> None:
        self.base = settings.ollama_base_url.rstrip("/")

    def embed(self, text: str) -> list[float]:
        response = httpx.post(
            f"{self.base}/api/embed",
            json={"model": settings.ollama_embed_model, "input": text},
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()
        embeddings = data.get("embeddings") or []
        if not embeddings:
            raise RuntimeError("Ollama returned no embedding")
        return embeddings[0]

    def chat(self, prompt: str) -> str:
        response = httpx.post(
            f"{self.base}/api/chat",
            json={
                "model": settings.ollama_chat_model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_ctx": 2048,
                    "num_predict": 128,
                },
            },
            timeout=180,
        )
        response.raise_for_status()
        data = response.json()
        try:
            return data["message"]["content"].strip()
        except (KeyError, TypeError) as exc:
            raise RuntimeError("Unexpected Ollama response") from exc


ollama = OllamaClient()


def cloud_agent(prompt: str) -> str:
    """Run the cloud path through the required Claude Agent SDK."""
    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is required for anthropic provider")

    from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock

    async def run() -> str:
        options = ClaudeAgentOptions(
            system_prompt="""You are The Lenny Growth Assistant. Answer only from the supplied transcript excerpts. Do not use outside knowledge. If the excerpts do not support an answer, say so clearly. Preserve source labels such as [S1]. Do not invent quotes or source details.""",
            model=settings.anthropic_model,
            max_turns=1,
            allowed_tools=[],
        )
        pieces: list[str] = []
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        pieces.append(block.text)
        return "".join(pieces).strip()

    return asyncio.run(run())


def generate(prompt: str) -> str:
    if settings.provider == "anthropic":
        return cloud_agent(prompt)
    if settings.provider == "ollama":
        return ollama.chat(prompt)
    raise RuntimeError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")
