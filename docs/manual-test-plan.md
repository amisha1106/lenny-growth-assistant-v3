# Manual UI Test Plan

1. Open the app and confirm the active provider is visible.
2. Create a new chat and ask a product/growth question.
3. Confirm the response contains source labels and the Sources panel shows traceable links.
4. Ask a follow-up question and confirm the same session is used.
5. Click New chat and confirm prior messages are absent.
6. Ask a question that is unsupported by the available transcripts and confirm the assistant does not fabricate evidence.
7. Generate a Ship 30 essay and inspect approximate length, hook, headings, useful takeaway, and source labels.
8. Generate a Markdown artifact and confirm it appears in the Artifact Viewer.
9. Generate an HTML artifact and confirm it renders in the sandboxed viewer.
10. Inspect generated HTML for script tags/event handlers and verify they are absent/blocked.
11. Stop Ollama and confirm the UI receives a readable service-unavailable message.
12. Switch to Anthropic with a valid API key and confirm provider status changes and cloud generation works.
13. Stop PostgreSQL and confirm `/health` reports degraded database state.
