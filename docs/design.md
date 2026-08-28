# Design

## Principles
- Make grounded Q&A the primary task.
- Keep evidence visible.
- Keep chat and artifact output side-by-side on desktop.
- Make provider and failure states understandable.
- Prefer simple, readable controls over decorative UI.

## Information architecture
- Header: product name, active provider, New chat.
- Left: conversation, composer, generation actions.
- Right: Artifact Viewer and sources.

## Interaction states
- Empty: explains what can be asked.
- Loading: send action is disabled.
- Answer: response and source list appear.
- Unsupported: explicit evidence limitation from backend.
- Artifact: generated result replaces the empty viewer.
- New session: starts an independent persisted context.
- API failure: readable error rather than raw exception.

## Responsive behavior
Below 800px, the artifact pane is hidden so the chat remains usable. The API still supports artifact generation for future mobile presentation.

## Accessibility
Semantic headings, labeled question input, keyboard Enter-to-send, readable contrast, native buttons, and no essential information conveyed only by color.

## Security UX
The viewer explains that generated HTML is untrusted and sandboxed. The backend sanitizes dangerous constructs before the iframe receives the document.
