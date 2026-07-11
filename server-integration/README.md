# Server Integration Contract

This directory defines the Git-based handoff between web ChatGPT writing sessions
and the server production node.

The old custom GPT Action workflow is not part of this contract. Web sessions and
server Codex exchange work through committed repository files.

## Roles

- Web ChatGPT is the default writing engine.
- Server scripts watch this repository for machine-readable work requests.
- Server Codex may do deep teardown only when a request explicitly allows it.
- Server Codex may write chapters only when a server write request explicitly
  allows it.
- Fanqie draft upload is performed by the server after a project is marked ready.

## Queues

### Sample Requests

Web sessions add one JSON file per sample request under:

`sample-requests/pending/<request_id>.json`

Every requested book must include both title and author. If a book cannot be
legally and automatically acquired, the server must mark it as manual material.

The request must also declare a legal acquisition basis. Server automation only
runs when the request or book declares an allowed basis and
`automation_allowed: true`.

Sample requests must use an oversized fallback pool. If the web workflow needs
`N` effective samples, it should set `min_effective_samples: N`,
`max_attempts: N * 5`, and provide at least `N * 5` candidate books sorted by
priority. The server stops as soon as the effective target is reached.

### Sample Results

Server workers write results under:

`sample-results/<request_id>/status.json`

The status file is also the progress file. Web sessions should poll or reread it
after submitting a sample request:

- missing file: request has not been written back by the server yet
- `running`: server worker has claimed the request and is processing it
- `completed` / `partially_completed`: usable result artifacts may be available
- `failed` / `manual_material_required`: web workflow must choose an allowed
  replacement sample or ask the user for manual material

When a request fails or returns too few effective samples, web ChatGPT should
submit a replacement request with `fallback_round` incremented by 1 and
`parent_request_id` set to the failed request. The default automatic fallback
limit is 3 rounds. Fallback selection should stay in the same genre first, then
expand to adjacent lists/platforms.

Allowed result artifacts include acquisition manifests, normalized packets,
basic statistics, and optional deep teardown outputs. Raw copyrighted full text
must not be committed unless the material is legally allowed to be stored in this
repository.

### Upload Readiness

Each novel project may declare Fanqie upload readiness in its `00_PROJECT.json`.
The server only uploads when all required fields are present and local project
QA has promoted the text to an upload-ready state.

Required upload fields are documented in:

`server-integration/schemas/project-upload-fields.schema.json`

Web-written formal text is not upload-ready merely because a Markdown audit
says PASS. Before project state can advance, the server must produce current
blob P0 and READY JSON evidence. New chapter ledgers are written as independent
`章节事实账本/CHxxx.json` shards using
`server-integration/schemas/chapter-ledger-shard.schema.json`; the accumulated
`08_章节事实账本.md` is a legacy readable aggregate and is not a required web
whole-file write target.

### Server Write Requests

Web sessions may ask the server to continue a project by adding one JSON file
under:

`server-write-requests/pending/<request_id>.json`

The request must point to an existing project path, request 1 to 4 chapters, and
declare `allow_server_codex: true`. This path consumes server Codex quota and is
reserved for explicit server-side handoff tests or production overflow.

## Polling

Recommended server polling interval:

- sample queue: every 5 minutes
- server write queue: every 2 minutes
- upload-ready scan: every 1 minute

Polling should fetch remote changes, inspect JSON files, and skip work already
claimed by another worker. High-frequency polling must not perform expensive
network downloads or uploads unless a new request is detected.

Operational commands are documented in:

`server-integration/SERVER_WORKER_RUNBOOK.md`

## Cost Policy

The default server sample pipeline is script-only:

1. source discovery
2. legal/access classification
3. SoNovel or other allowed acquisition adapter
4. normalization
5. packet extraction
6. basic statistics
7. Git result commit

Deep teardown with Codex is optional and must be explicitly requested with:

- `analysis_engine`: `server_codex`
- `allow_codex`: `true`
- `codex_scope`: `packet_deep_teardown`

Server-side writing is optional and must be explicitly requested with:

- `allow_server_codex`: `true`
- `target_mode`: `continue_formal`
- `quality_profile`: `v2.2-LTS-strong`

## Safety

Server workers must not:

- bypass paywalls, login controls, CAPTCHA, DRM, or anti-crawl controls
- force-push this repository
- overwrite web session branches
- upload to Fanqie without account and work identity verification
- treat filename similarity as book identity
