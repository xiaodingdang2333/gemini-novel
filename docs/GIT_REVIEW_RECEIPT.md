# GIT_REVIEW_RECEIPT

`GIT_REVIEW_RECEIPT` is the repository-backed semantic review mode used by the
current workflow. The server validates evidence supplied in the receipt; it
never invents a PASS result and never converts missing, unknown, truncated or
unavailable checks into PASS.

The default receipt path is `章节审查/CH{number:03d}_SEMANTIC_REVIEW.json`.
Its schema is `workflow/current/GIT_REVIEW_RECEIPT.schema.json`.

## Required evidence

Every receipt must:

- use schema version `2.0` and reviewer type `WEB_CHATGPT_CHAPTER_REVIEW`;
- bind the exact project ID, chapter ID, draft raw-byte SHA-256 and byte count;
- attest `full_text_read: true` and record source byte count, line count, review
  start/completion timestamps and a unique review session ID;
- contain non-empty, chapter-specific findings at the top level and for every
  required quality dimension;
- reject placeholder or repetitive findings;
- become invalid after any draft-byte change;
- use `PASS`, `BLOCKED`, or—only for approved risk dimensions—`BORDERLINE`.

Normal chapters use:

```json
{"owner_approval": {"status": "NOT_REQUIRED"}}
```

The following special cases require an explicit `APPROVED` object with
`approved_by`, `approved_at`, `evidence_ref`, `content_sha256`, and matching `approval_scope`:

- `LENGTH_EXCEPTION`
- `RETROSPECTIVE_IMPORT`
- `ORIGINALITY_BORDERLINE`
- `SOURCE_CONTAMINATION_BORDERLINE`
- `PUBLISHED_FORMAL_EDIT`
- `GATE_OVERRIDE` (must also list concrete `overridden_gates`; it cannot override prohibited quality failures)

`BORDERLINE` may be approved only for `originality_risk` or
`source_contamination`. Approval cannot override continuity, character,
language, craft, readability, pacing, missing evidence or a failed machine
check.

## Batch and promotion rules

Validation is atomic for the complete contiguous candidate batch. If any
chapter is blocked, unreadable, stale or unreviewed, the whole batch is
`BLOCKED`; a passing prefix is never promoted.

Promotion is available only through `apply_successful_promotion()`. Before any
formal file is written, it rechecks:

- complete-batch PASS status;
- every chapter result and empty blocking reasons;
- length PASS and body hash evidence;
- semantic receipt path, receipt hash and draft hash;
- unchanged draft and receipt bytes after validation;
- contiguous chapter numbering and unchanged project state.

It then copies the exact reviewed draft, verifies the formal SHA, writes a
chapter evidence bundle and advances `formal_until` atomically.

## Git change protection

`formal_change_gate.py` protects direct Git changes that bypass the dispatcher:

- a newly added `正文/CHxxx_*.md` requires a matching chapter evidence bundle;
- any modification or deletion of a file already present in `正文/` requires
  `章节审查/CHxxx_FORMAL_EDIT_APPROVAL.json` conforming to
  `workflow/current/FORMAL_EDIT_APPROVAL.schema.json`;
- the approval must use scope `PUBLISHED_FORMAL_EDIT` and bind both the prior
  SHA-256 and the proposed SHA-256, or the literal `DELETED` marker.

Novel completion, project archival, production-branch deletion and batch size
do not require owner approval by themselves.
