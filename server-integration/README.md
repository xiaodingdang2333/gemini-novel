# Server Integration Contract

This directory defines the Git-based handoff between web ChatGPT writing sessions and the server production node.

The old custom GPT Action workflow is not part of this contract. Web sessions and server tools exchange work through committed repository files.

## Roles

- Web ChatGPT is the default and complete novel-production owner.
- The server has exactly three default responsibilities: market-sample book download, Packet upload through Git handoff, and Fanqie draft-box upload for an exact READY-validated authorized range.
- Server Codex may perform any other task only after the user explicitly delegates that exact task in the current conversation.
- Fanqie upload is drafts only; the server never publishes, releases or schedules publication.

## Queues

### Sample Requests

Web sessions add one JSON file per sample request under:

`sample-requests/pending/<request_id>.json`

Every requested book must include both title and author. If a book cannot be legally and automatically acquired, the server must mark it as manual material.

The request must also declare a legal acquisition basis. Server automation only runs when the request or book declares an allowed basis and `automation_allowed: true`.

Sample requests must use an oversized fallback pool. If the web workflow needs `N` effective samples, it should set `min_effective_samples: N`, `max_attempts: N * 5`, and provide at least `N * 5` candidate books sorted by priority. The server stops as soon as the effective target is reached.

### Sample Results and Packet Handoff

Server workers write results under:

`sample-results/<request_id>/status.json`

The status file is also the progress file. Web sessions should poll or reread it after submitting a sample request:

- missing file: request has not been written back by the server yet;
- `running`: server worker has claimed the request and is processing it;
- `completed` / `partially_completed`: usable result artifacts may be available;
- `failed` / `manual_material_required`: web workflow must choose an allowed replacement sample or ask the user for manual material.

When a request fails or returns too few effective samples, web ChatGPT should submit a replacement request with `fallback_round` incremented by 1 and `parent_request_id` set to the failed request. The default automatic fallback limit is 3 rounds. Fallback selection should stay in the same genre first, then expand to adjacent lists/platforms.

Allowed result artifacts include acquisition manifests, normalized Packets, basic statistics, and optional explicitly authorized deep-teardown outputs. Raw copyrighted full text must not be committed unless the material is legally allowed to be stored in this repository.

### Upload Readiness and Draft-Box Upload

Each novel project may declare Fanqie upload readiness in its project metadata. The server only uploads when all required fields are present and the exact upload range has been promoted to READY by the web-owned quality workflow.

Required upload fields are documented in:

`server-integration/schemas/project-upload-fields.schema.json`

Web ChatGPT is responsible for actual current-blob P0, semantic review, length/surface validation, READY promotion, chapter-ledger shards, checkpoints, state application and transaction closure. A prose-only/model-written PASS is not machine evidence; the actual canonical scripts must run and bind evidence to the exact current Git blob.

The server upload worker verifies READY evidence and the approved exact range, then performs transport to the Fanqie draft box only. It must not alter prose, broaden the range or publish.

New chapter ledgers are written as independent `章节事实账本/CHxxx.json` shards using `server-integration/schemas/chapter-ledger-shard.schema.json`; the accumulated `08_章节事实账本.md` remains a legacy readable aggregate.

### Non-default Server Write Requests

A web session may create `server-write-requests/pending/<request_id>.json` only after the user explicitly delegates that named server task in the current conversation.

Every request must satisfy schema version 1.2 and include:

- `allow_server_codex: true`;
- `user_explicit_server_authorization: true`;
- `authorization_source: current_conversation`;
- a narrow `authorized_scope`;
- `authorization_timestamp` not earlier than the user's instruction;
- the normal pinned branch, base commit, router, ruleset and registry fields.

Legacy or implied authorization is invalid. Pending requests lacking these fields must be skipped or cancelled.

## Polling

Recommended server polling interval:

- sample queue: every 5 minutes;
- explicitly authorized server-write queue: every 2 minutes;
- upload-ready scan: every 1 minute.

Polling should fetch remote changes, inspect JSON files, and skip work already claimed by another worker. High-frequency polling must not perform expensive network downloads or uploads unless a new eligible request is detected.

Operational commands are documented in:

`server-integration/SERVER_WORKER_RUNBOOK.md`

## Cost Policy

The default server sample pipeline is script-only:

1. source discovery;
2. legal/access classification;
3. SoNovel or another allowed acquisition adapter;
4. normalization;
5. Packet extraction;
6. basic statistics;
7. Git result commit/upload.

Deep teardown with server Codex is optional and must be explicitly requested with:

- `analysis_engine: server_codex`;
- `allow_codex: true`;
- `codex_scope: packet_deep_teardown`.

Non-default server-side writing or quality work is optional and additionally requires the current-conversation explicit authorization fields defined above.

## Safety

Server workers must not:

- bypass paywalls, login controls, CAPTCHA, DRM, or anti-crawl controls;
- force-push this repository;
- overwrite web session work;
- upload to Fanqie without account, work identity, exact-range and READY verification;
- publish or schedule publication;
- treat filename similarity as book identity;
- execute non-default work without explicit current-conversation user authorization.
