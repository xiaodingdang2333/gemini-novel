# Directional Sample Orchestrator Runbook

## Purpose

Use this coordinator when one web-submitted research task contains multiple mandatory functional directions and every direction must independently produce one valid sample result.

The number of directions is **not fixed by the server**. It is read from the parent task's `directions` array.

Examples:

- if the web task submits 3 directions, the parent succeeds only after all 3 pass;
- if the web task submits 6 directions, the parent succeeds only after all 6 pass;
- if the web task submits 8 directions, the parent succeeds only after all 8 pass.

`success_policy.required_direction_count` must exactly equal `len(directions)`. A mismatch is a configuration error and the coordinator must fail closed instead of guessing.

## Current task

The current task is:

`MALE-LANE-6D5-20260716`

This particular task contains six directions and five ordered candidates per direction. Six is only the value submitted for this task; it is not a permanent workflow constant.

Directions run sequentially. Candidate books inside one direction are tried in the submitted order until the first valid result or all candidates in that direction fail.

## Success semantics

The parent task may be marked `completed` only when:

1. every direction present in the parent task has produced one effective result;
2. each result has been uploaded to Git;
3. each result material scope exactly matches its own direction requirement;
4. a direction marked `full_authorized_text` has a full-text-backed and content-validated teardown result;
5. a `key_chapter_packet` must never satisfy a full-text direction;
6. every teardown passes substantive-content validation rather than merely existing as a file.

Successes from one direction cannot compensate for failure in another direction.

If one direction exhausts all candidates without a qualifying result, that direction remains unresolved and the parent task cannot be completed.

## Web task contract

The web side owns and submits:

- direction count;
- direction order;
- direction ID and name;
- functional coverage duty;
- candidate title-author pairs for each direction;
- material scope for each direction;
- whether full text is required;
- the reason for the selected material depth;
- key-chapter selection parameters when applicable.

The server must not invent, merge, remove or hard-code directions. It executes the parent task exactly as submitted.

## Timer command

Run the coordinator before the ordinary sample worker:

```bash
python3 /home/admin/chatgpt-novel-production-system/scripts/novel_git_directional_sample_orchestrator.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --task-id <WEB_SUBMITTED_TASK_ID> \
  --execute --git-commit --git-push
```

For the current task, `<WEB_SUBMITTED_TASK_ID>` is:

```text
MALE-LANE-6D5-20260716
```

Then run the existing sample worker:

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --run-codex \
  --limit 1 --json
```

Recommended loop order:

1. `git pull --ff-only`;
2. discover pending parent tasks under `sample-orchestrations/pending/`;
3. run the directional coordinator for the selected parent task ID;
4. run the ordinary sample worker with `--limit 1`;
5. on the next loop, validate the current direction result and teardown content;
6. only after validation does the coordinator enqueue the next submitted direction.

## Files

For any parent task `<TASK_ID>`:

- parent task: `sample-orchestrations/pending/<TASK_ID>.json`
- parent status: `sample-orchestrations/results/<TASK_ID>/status.json`
- child request: `sample-requests/pending/<TASK_ID>-<DIRECTION_ID>.json`
- child result: `sample-results/<TASK_ID>-<DIRECTION_ID>/status.json`

Only the current direction child request is created in the ordinary pending queue. Future directions remain inside the parent task until their predecessor is resolved according to the submitted execution policy.

## Full-text handling

For `full_authorized_text` directions:

- full text remains server-local unless a separate legal storage basis permits committing it;
- Git stores source reference, content hash, chapter index, quality audit, structured teardown and teardown-validation receipt only;
- failure to obtain full text advances to the next candidate in the same direction;
- the worker must not silently downgrade to a key-chapter Packet;
- a full-text direction cannot pass until its full-text-backed teardown passes substantive-content validation.

## Non-hard-coding rule

Do not write logic such as:

- `required_direction_count = 6`;
- `for direction in D1..D6`;
- `completed when six results exist`;
- fixed direction names in worker code.

Always derive direction count, IDs, order and material requirements from the current web-submitted parent task.
