# Product Requirements Document — The Lenny Growth Assistant

## 1. Discovery brief

### User and problem
The primary user is a product or growth practitioner who wants to quickly answer a product/growth question, turn the answer into reusable written content, or create a presentable artifact. The assistant removes the need to manually search transcripts, remember which episode contained a lesson, and construct prompts for different output formats.

### Success metric
A primary operational success metric is **grounded answer success rate**: in a manual evaluation set, at least 90% of factual answer claims should be traceable to retrieved transcript sources. A second target is that a fresh evaluator can start the application using the documented setup in under 10 minutes once the required local model is installed.

### Assumptions
- The public Lenny starter repository is sufficient for the take-home demonstration; the larger archive is outside the intentionally small scope.
- The evaluator has Docker Desktop and can run a small Ollama model locally.
- A cloud Anthropic API key is optional for local demonstration but the cloud integration must exist.
- No end-user authentication is required because the brief asks for session isolation/persistence, not identity management.
- Transcript source URLs in GitHub are adequate provenance for the evaluation.

### Scope choices
**Included:** grounded Q&A, independent persisted sessions, source attribution, Ollama/local model, Anthropic/Claude Agent SDK cloud path, Ship 30 writing skill, Markdown/HTML artifacts, in-app viewer, basic HTML isolation, health/logging, Docker Compose, tests and handoff docs.

**Excluded:** user accounts, team permissions, streaming tokens, analytics dashboards, multi-agent workflows, separate frontend build tooling, and a separate vector database. These features add complexity without materially improving the required evaluation path.

### Risks and trade-offs
- **Hallucination:** retrieval context and explicit grounding instructions; unsupported questions return an evidence limitation.
- **Local-model quality:** use a very small model because the candidate machine has limited RAM; document the trade-off.
- **Latency:** local inference and embedding can be slower; timeouts are explicit.
- **Cost:** local Ollama is the demo path; cloud mode is configurable.
- **Data leakage:** secrets are excluded from Git; logs do not print prompt contents or keys.
- **Unsafe artifacts:** generated HTML is sanitized and rendered in a sandboxed iframe with script execution disabled.
- **Retrieval quality:** pgvector keeps infrastructure simple, but top-k retrieval is deliberately transparent and easy to tune.

## 2. User flows

1. Open application → persisted session is created if needed → ask question → retrieve transcript chunks → grounded response + sources.
2. Ask a follow-up → same session history is included → response remains contextual.
3. New chat → new session ID → no previous session context.
4. Generate Ship 30 essay → retrieve evidence → grounded answer → dedicated writing skill → artifact viewer.
5. Generate Markdown/HTML artifact → retrieve evidence → model generation → sanitize HTML if applicable → viewer.

## 3. Acceptance criteria

- FastAPI API is available and health endpoint reports provider/database state.
- Sessions are independently persisted in PostgreSQL.
- Answers use retrieved transcript material and expose source metadata.
- Unsupported retrieval produces an explicit evidence limitation.
- Provider is selected by configuration; Ollama is the local demo provider and Anthropic uses Claude Agent SDK.
- Ship 30 output is approximately 1,250 words and follows the encoded style principles.
- Markdown and HTML/CSS artifacts render inside the application.
- HTML cannot execute scripts in the viewer.
- Docker Compose provides reproducible startup for the application and PostgreSQL.
- Tests cover core API/security contracts.

## 4. Implementation plan

1. Start PostgreSQL and FastAPI with Docker Compose.
2. Install/configure Ollama and local models on the host.
3. Run ingestion to download the public starter dataset and populate pgvector.
4. Validate grounded Q&A and session persistence.
5. Validate Ship 30 and artifact flows.
6. Run tests and manual test plan.
7. Record demo and perform a fresh-clone check.
