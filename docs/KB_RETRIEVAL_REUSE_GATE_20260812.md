# KB Retrieval / Reuse Hard Gate — 2026-08-12

This change closes the gap where a new-book executor could perform local collision research without proving that the existing teardown knowledge base had been fully searched and materially used.

Final behavior:

- P2→P3 requires deterministic traversal of all structured market-kb knowledge sources.
- Raw sample full text is not globally injected into planning context.
- Each required planning duty receives a reuse-or-gap decision.
- Registered same-book samples cannot be silently full-torn-down again; changed content uses incremental update.
- Each P3 option records the knowledge IDs it actually consumed and how the function was transformed.
- Every high-relevance retrieval hit must be consumed or explicitly rejected with a reason.
- New structural full-text samples use BOOK_TEARDOWN + SOURCE_QUALITY_MAP so reusable knowledge remains searchable with chapter evidence and contamination boundaries.

This document is informational; canonical enforcement lives under workflow/current and scripts/novel_quality_runtime.
