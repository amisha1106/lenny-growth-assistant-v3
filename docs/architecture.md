# Architecture

## Overview

```text
Browser (HTML/CSS/JS)
        |
        v
     FastAPI
   /    |     \
  v     v      v
Sessions RAG  Artifact APIs
  |      |       |
  v      v       v
Postgres + pgvector   Agent/Model Router
                         /          \
                     Ollama       Claude Agent SDK
                         |
                         v
                  Lenny transcript KB
```

## Components

- **Frontend:** one static HTML page served by FastAPI. No Node build chain.
- **API:** FastAPI routes for health, sessions, messages, chat, Ship 30, and artifacts.
- **Persistence:** PostgreSQL stores sessions, messages, source documents, and chunks.
- **Vector retrieval:** pgvector stores 768-dimensional Ollama embeddings and performs cosine-distance ranking.
- **Agent layer:** `app/agent.py` owns grounding instructions and context assembly. The cloud provider path executes through the Anthropic Claude Agent SDK; the local path uses the same agent prompt through the Ollama model client.
- **Model router:** `app/llm.py` selects `ollama` or `anthropic` from configuration. Application code does not change when the provider changes.
- **Skills:** `app/artifacts.py` contains dedicated Ship 30 and artifact generation behaviors rather than one generic prompt.

## Database schema

### sessions
- `id` primary key
- `created_at`
- `user_metadata` JSON

### messages
- `id` primary key
- `session_id` foreign key
- `role`
- `content`
- `created_at`

### documents
- `id` primary key
- `title`
- `source_type`
- `source_url`
- `published_at`
- `metadata_json`

### chunks
- `id` primary key
- `document_id` foreign key
- `content`
- `chunk_index`
- `embedding vector(768)`

## API contracts

- `GET /health` → `{status, database, provider}`
- `POST /api/sessions` → `{session_id}`
- `GET /api/sessions/{session_id}/messages` → persisted messages
- `POST /api/chat` → `{answer, sources, provider}`
- `POST /api/ship30` → `{content, sources, provider}`
- `POST /api/artifacts` → `{kind, content, sources, provider}`

## Ingestion/retrieval

The ingestion script downloads the repository's `main` branch as a ZIP using the GitHub archive endpoint, avoiding a runtime dependency on Git. Markdown documents are cleaned, chunked with configurable overlap, embedded locally with Ollama, and persisted with a traceable source URL. Re-running ingestion clears and rebuilds chunks for existing documents, making refresh behavior deterministic.

At query time, the question is embedded with the same embedding model and ranked against pgvector using cosine distance. Top-k chunks are returned with document metadata and explicit source labels.

## Agent routing

The grounded prompt includes recent session history, the current question, and retrieved excerpts. `LLM_PROVIDER=ollama` uses local Ollama for the required demo. `LLM_PROVIDER=anthropic` invokes the Claude Agent SDK and uses the configured Anthropic model.

## Artifact security

Generated HTML is treated as untrusted. Server-side defense-in-depth removes scripts, embedded frames/objects, event-handler attributes, and dangerous URL schemes. The browser then renders the result in an iframe with `sandbox="allow-forms"`; scripts, same-origin access, popups, and top-level navigation are not granted. The generated artifact is therefore presented as a restricted document rather than trusted application code.

## Deployment topology

Docker Compose runs PostgreSQL and the FastAPI application. For the low-RAM candidate environment, Ollama runs on the Windows host and the container reaches it through `host.docker.internal`. This avoids running a second heavy service inside Docker.

## Trade-offs

- Static frontend over React/Next.js reduces build and dependency complexity.
- PostgreSQL + pgvector avoids another database service.
- Public starter dataset makes the evaluation reproducible.
- Small local model favors hardware feasibility over maximum language quality; cloud mode provides a higher-quality path when an API key is available.
