# Long Running Production Offload Plan

Feasibility: `MEDIUM_TO_HIGH`

Scope correction, 2026-07-09:

The deprecated "web Custom GPT + `services/novel-actions` Action" workflow is not the offload target. Any long-running production offload should be redesigned around the current 2.2-LTS Git repository workflow and its auditable artifacts.

## Server Should Own

- continuous 8-10 chapter windows;
- 30+ chapter batches;
- old draft audits;
- body-level remediation;
- current-blob P0 metric manifests;
- Strong QA batch execution;
- chapter promotion and upload queues;
- resumable state snapshots;
- failure logs and retry state.

## Web Should Own

- book direction;
- market interpretation;
- concept selection;
- workflow rule evolution;
- human-facing summaries;
- approval decisions.

## Minimal Offload Contract

Possible future server job start, based on Git artifacts rather than old Action state:

```json
{
  "book_id": "...",
  "mode": "write|revise|audit|upload",
  "from": 51,
  "to": 60,
  "quality_profile": "strong",
  "approval_mode": "review|auto"
}
```

Server status:

```json
{
  "job_id": "...",
  "status": "queued|running|needs_review|completed|failed",
  "current_stage": "chapter_qa",
  "completed_chapters": [51, 52],
  "blocked_chapter": null,
  "artifact_refs": [],
  "next_user_decision": null
}
```

Server final:

```json
{
  "completed": true,
  "formal_chapters": [51, 52, 53, 54],
  "qa_passed": true,
  "p0_manifest": "path",
  "handoff_snapshot": "path",
  "upload_status": "not_requested|draft_uploaded|failed"
}
```

## Required Safety

- one active write/revision job per book unless explicitly parallel-safe;
- idempotency keys per chapter;
- no full-response dumps;
- no hidden schema;
- no upload unless QA and approval mode allow it.
