# GIT_REVIEW_RECEIPT

`GIT_REVIEW_RECEIPT` is a no-model semantic-review mode. Web ChatGPT, under
owner supervision, writes a JSON receipt into the project repository; the
server only validates that receipt and never creates a formal PASS receipt.
It does not call a paid API.

Configure it per project in `AUTOMATION_MANIFEST.json`:

```json
{
  "semantic_review_mode": "GIT_REVIEW_RECEIPT",
  "artifact_layout": {
    "review_receipt": {
      "directories": ["章节审查"],
      "patterns": ["{chapter}_SEMANTIC_REVIEW.json"]
    }
  }
}
```

The safe default path is `章节审查/CH{number:03d}_SEMANTIC_REVIEW.json`.
Paths are explicit, project-root confined, and multiple candidates fail closed.
The schema is `workflow/current/GIT_REVIEW_RECEIPT.schema.json`.

Each receipt must bind the exact project ID, normalized chapter ID and the
raw-byte SHA-256 of the draft used for validation. SHA-256 is calculated as
`hashlib.sha256(draft_path.read_bytes()).hexdigest()`; no trimming, newline or
Unicode normalization is performed. Any draft byte change invalidates the
receipt. Required dimensions are `native_language_quality`, `continuity`,
`character_consistency`, `pacing_and_paid_hook`, and `originality_risk` (plus
the dimensions required by the selected validation profile). The only accepted
reviewer type is `WEB_CHATGPT_OWNER_SUPERVISED`; all dimensions, the top-level
result, owner approval, timestamp and findings are validated.

`DRY_RUN` reads and validates without writing. `BLOCKED_ONLY` may write a
failure/status receipt but never promotes, even when every gate passes.
`FULL` remains an explicit mode and is not enabled by this change.

This receipt proves a traceable, SHA-bound, owner-supervised review assertion;
it cannot prove the quality or authenticity of the human review by itself.
The web workflow should write the receipt only after reviewing the exact draft,
using UTC ISO-8601 `reviewed_at`, all required dimensions, findings arrays, and
`owner_approved: true`. It must not use fixture reviewers, fixed PASS values,
or copy a receipt between projects or chapters.
