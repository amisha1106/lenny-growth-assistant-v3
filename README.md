# The Lenny Growth Assistant

A small, deployable AI assistant for the Forward Deployed Engineer take-home assessment.

## What it does

- Answers product/growth questions grounded in the public Lenny starter transcript dataset.
- Shows source metadata for retrieved evidence.
- Persists independent chat sessions and messages in PostgreSQL.
- Uses Ollama locally for the required demo and supports Anthropic Claude through the Claude Agent SDK as a cloud provider.
- Includes a dedicated Ship 30 for 30 writing skill.
- Generates Markdown and HTML/CSS artifacts.
- Renders artifacts in an in-app viewer; generated HTML is sanitized and sandboxed.
- Includes Docker Compose, health checks, structured logs, tests, and handoff documentation.

## Deliberate scope

The assignment does not prescribe a frontend framework, so the UI is plain HTML/CSS/JavaScript served by FastAPI. The public starter dataset is used for the take-home. No separate vector database, Node build system, authentication system, or microservices are introduced because they are not required for the evaluation path.

## Prerequisites

- Docker Desktop with Compose.
- Ollama installed and running on the host for the local demo.
- Internet access for first-time dataset/model setup.
- Optional Anthropic API key for cloud mode.

## Quick start

1. Copy `.env.example` to `.env`.
2. Start the application and PostgreSQL:

```bash
docker compose up --build
```

3. On the host, install the configured local models:

```bash
ollama pull qwen2.5:0.5b-instruct
ollama pull nomic-embed-text
```

4. Ingest the transcript knowledge base:

```bash
docker compose exec app python scripts/ingest.py
```

5. Open `http://localhost:8000`.

### Local Ollama connection

The default `OLLAMA_BASE_URL` is:

```text
http://host.docker.internal:11434
```

This assumes Ollama is running directly on Windows. The project intentionally does not run an Ollama container by default to conserve RAM on low-memory machines.

## Cloud mode

Set in `.env`:

```env
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=your-key
```

The cloud path uses the Anthropic Claude Agent SDK. Do not commit `.env` or any secret.

## Configuration

- `LLM_PROVIDER`: `ollama` or `anthropic`
- `OLLAMA_BASE_URL`
- `OLLAMA_CHAT_MODEL`
- `OLLAMA_EMBED_MODEL`
- `ANTHROPIC_API_KEY`
- `ANTHROPIC_MODEL`
- `DATABASE_URL`
- `TOP_K`
- `CHUNK_SIZE`
- `CHUNK_OVERLAP`

## Tests

```bash
docker compose exec app pytest -q
```

## Troubleshooting

- **Ollama unavailable:** ensure Ollama is running, verify `ollama list`, and check `OLLAMA_BASE_URL`.
- **Model missing:** pull both the chat and embedding models named in `.env`.
- **No sources:** rerun ingestion and inspect app logs.
- **Database failure:** run `docker compose ps` and `docker compose logs db`.
- **Anthropic failure:** verify the API key and provider setting.
- **Slow local responses:** use the smallest supported model, reduce `TOP_K`, or use cloud mode when available.
- **HTML artifact:** the backend sanitizes untrusted HTML and the frontend uses a sandboxed iframe without script permission or same-origin access.

## Required deliverables checklist

- [ ] Public GitHub repository
- [ ] README
- [ ] PRD
- [ ] `design.md`
- [ ] `architecture.md`
- [ ] Sanitized coding-agent transcripts/logs
- [ ] Automated tests + manual UI plan
- [ ] 2–3 minute camera-on demo uploaded to YouTube
- [ ] Fresh-clone verification
