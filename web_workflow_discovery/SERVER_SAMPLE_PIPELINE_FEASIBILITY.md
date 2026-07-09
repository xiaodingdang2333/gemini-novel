# Server Sample Pipeline Feasibility

Feasibility: `MEDIUM`

The server is suitable for automating sample acquisition preparation, but only within legal access boundaries.

Automatically suitable source categories:

- public domain texts;
- explicit open-license texts;
- official download endpoints;
- user-provided files;
- user-authorized local materials;
- sites that clearly allow automated access/download.

Not suitable for automatic acquisition:

- paywalled novels;
- subscription-only content;
- login-gated content without explicit user-provided export;
- DRM or encrypted files;
- captcha/anti-bot protected flows;
- unauthorized pirate full-text sources.

Repository additions needed:

- `REQUIRED_SAMPLE_QUEUE.jsonl` or equivalent;
- source candidate manifest;
- legal access decision log;
- acquisition manifest;
- normalized text manifest;
- source quality audit status;
- fingerprint registry;
- dedup result registry;
- Git handoff status.

Identity resolution:

- require title + author;
- normalize title variants;
- store opening fingerprint, catalog fingerprint, content hash and chapter hashes;
- reject same-title ambiguous samples until identity evidence is enough.

Quality audit:

- check complete text versus trial-only text;
- chapter continuity;
- wrong-book/mixed-book detection;
- encoding/garbage text;
- repeated ads and watermarks;
- truncation;
- catalog-only or review-only files.

Git automation:

- fetch first;
- inspect local status;
- avoid force push and hard reset;
- serialize sample commits;
- commit message such as `samples: add authorized acquisition batch <batch_id>`;
- record commit hash and push result.

Expected reduction:

For allowed sources, the server can remove about 5 of 6 user manual steps. The remaining user step is authorization or confirmation when legal access cannot be established automatically.

Samples that remain `MANUAL_MATERIAL_REQUIRED`:

- any target without allowed automated full-text access;
- any ambiguous title/author identity;
- any source requiring account/login/captcha/DRM/paywall bypass;
- any copyright-protected full text available only through unauthorized mirrors.

