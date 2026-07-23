# Active Ruleset Manifest

Entrypoint: `CURRENT.json`

## Active workflow

- `system.workflow_version`: `2.2-LTS`
- `system.workflow_path`: `workflow/v2.2-LTS`
- workflow status: `LTS`
- active version: `2.2-LTS plus mandatory/active overlays`

## Canonical machine discovery

Always load:

- `workflow/v2.2-LTS/workflow.json`
- `workflow/v2.2-LTS/EFFECTIVE_RULESET.json`
- `workflow/v2.2-LTS/PROTOCOL_INDEX.json`
- `workflow/v2.2-LTS/PROTOCOL_GATE_BINDINGS.json`
- every file listed by `protocol_gate_binding_overlays`

The authoritative rule-file count and blob closure are stored in `EFFECTIVE_RULESET.json`; this Markdown file is navigation only.

## Sample-selection 5N gate

Before a sample download list may be shown, load and execute:

- `WORKFLOW_SAMPLE_SELECTION_5N_MACHINE_GATE_PATCH_20260723.md`;
- `SAMPLE_SELECTION_5N_GATE.schema.json`;
- `PROTOCOL_GATE_BINDINGS_SAMPLE_SELECTION_5N_PATCH_20260723.json`;
- `validate_sample_selection_5n_gate.py`;
- `test_sample_selection_5n_gate.py`;
- `run_sample_selection_5n_local_gate.py`.

The authoritative verification path is local:

`python scripts/novel_quality_runtime/run_sample_selection_5n_local_gate.py --receipt <LOCAL_RECEIPT_PATH>`

A PASS local receipt plus manual diff review authorizes merge. GitHub Actions is optional secondary verification and is not required when Actions quota, billing, budget, or runner availability prevents execution.

Required transition:

`SAMPLE_COVERAGE_CHECK`
→ `SAMPLE_SELECTION_REQUEST`
→ `SAMPLE_SELECTION_5N_MACHINE_GATE`
→ `USER_VISIBLE_SAMPLE_DOWNLOAD_LIST`
→ `BLOCKED_PENDING_HUMAN_SAMPLE_UPLOAD`

Without a `SAMPLE_SELECTION_GATE_RECEIPT.status=PASS` bound to the exact request SHA256, neither of the final two transitions is allowed.

## Boundary with the existing teardown gate

- This gate validates the **pre-download candidate pool**.
- The existing new-book teardown 5N gate validates the **uploaded, deduplicated and analyzed effective sample set**.
- They are sequential and do not replace each other.

## Fail-closed rules

- Each direction is checked independently: required candidates = `5 × N`.
- A correct grand total cannot hide a short direction.
- Duplicate title+author entries do not count.
- Cross-direction duplicates fail.
- Missing title, author, selection reason, dedup state or ruleset-load evidence fails.
- Markdown claims and conversational confirmation cannot replace the machine receipt.
