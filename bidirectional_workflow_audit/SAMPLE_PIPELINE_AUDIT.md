# Sample Pipeline Audit

Feasibility: `MEDIUM`

## Current Web Strength

The web repository already has:

- sample registry;
- title+author identity policy;
- source quality statuses;
- dedup artifacts;
- staging;
- KB batch merge transactions;
- saturation logic.

## Current Server Strength

The server already has:

- SoNovel packet tooling;
- ranking queue with concurrency 1-3;
- success limit up to 6;
- timeout and stop behavior;
- cache cleanup;
- official platform fallback ordering in market jobs;
- tests for queue concurrency and platform ordering.

## Missing Server Pieces

- explicit legal access decision;
- source candidate manifest;
- user authorization record;
- durable required sample queue;
- general text normalization manifest;
- complete source quality audit registry;
- fingerprint registry;
- Git commit/push automation with safety locks;
- web-visible `NEW_SAMPLE_BATCH`.

## Legal Boundary

Server automation may only acquire:

- public domain;
- open license;
- official downloads;
- user-provided or user-authorized files;
- sites explicitly allowing automated access.

Everything else is:

`MANUAL_MATERIAL_REQUIRED`

## Proposed Machine State

`required_sample_queue.jsonl` fields:

- sample_request_id
- book_title
- author
- channel
- genre
- target_platform
- research_purpose
- priority
- request_source
- requested_at
- identity_confidence
- acquisition_status
- legal_access_status
- source_quality_status
- dedup_status
- teardown_status
- kb_merge_status

## Expected User Burden Reduction

For allowed sources, manual steps can drop from about six to one:

- user only approves or supplies authorization/material when needed.

For protected or ambiguous sources, user work remains necessary.

