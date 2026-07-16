# Directional Sample Orchestrator Runbook

## Purpose

Use this coordinator when one research task contains multiple mandatory functional directions and every direction must independently produce one valid sample result.

The current task is:

`MALE-LANE-6D5-20260716`

It contains six directions, five ordered candidates per direction. Directions run sequentially. Candidate books inside one direction are tried in order until the first valid result or all five fail.

## Success semantics

The parent task may be marked `completed` only when:

1. D1 through D6 have each produced one effective result;
2. the result has been uploaded to Git;
3. the result material scope exactly matches the direction requirement;
4. a direction marked `full_authorized_text` has a full-text-backed teardown result;
5. a ten-chapter `key_chapter_packet` must never satisfy a full-text direction.

If any direction exhausts all five candidates without a qualifying result, the parent task is `failed`. Successes from another direction cannot compensate for the failed direction.

## Timer command

Run the coordinator before the ordinary sample worker:

```bash
python3 /home/admin/chatgpt-novel-production-system/scripts/novel_git_directional_sample_orchestrator.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --task-id MALE-LANE-6D5-20260716 \
  --execute --git-commit --git-push
```

Then run the existing sample worker:

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --run-codex \
  --limit 1 --json
```

Recommended loop order every five minutes:

1. `git pull --ff-only`;
2. run directional coordinator;
3. run ordinary sample worker with `--limit 1`;
4. on the next loop, the coordinator validates the current direction result;
5. only after validation does it enqueue the next direction.

## Files

- parent task: `sample-orchestrations/pending/MALE-LANE-6D5-20260716.json`
- parent status: `sample-orchestrations/results/MALE-LANE-6D5-20260716/status.json`
- child requests: `sample-requests/pending/MALE-LANE-6D5-20260716-D1.json` through `D6.json`
- child results: `sample-results/MALE-LANE-6D5-20260716-D1/status.json` through `D6/status.json`

Only the current direction child request is created in the ordinary pending queue. Future directions remain inside the parent task until their predecessor passes.

## Full-text handling

For `full_authorized_text` directions:

- full text remains server-local unless a separate legal storage basis permits committing it;
- Git stores source reference, content hash, chapter index, quality audit and structured teardown only;
- failure to obtain full text must advance to the next candidate in the same direction;
- the worker must not silently downgrade to a key-chapter Packet;
- if all five full-text candidates fail, the direction and parent task fail.
