# Data directory

The transcript corpus is intentionally not committed. Run:

```bash
docker compose exec app python scripts/ingest.py
```

The script downloads the public starter repository into `data/lenny/`, chunks Markdown, embeds it with Ollama, and stores documents/chunks in PostgreSQL + pgvector.
