# Historical Parallel Dispatcher Control Plane — disabled in 4.2.0

This document describes the pre-4.2 GitHub production-branch polling architecture. It is retained only so historical receipts and server incidents remain explainable.

It is **not a current production entrypoint**. Workflow 4.2.0 uses:

**Web ChatGPT → DRC direct five-chapter upload → server deterministic checks → read-only GPT-6 Luna/max review → server commit/push origin/main → exact post-push blob verification.**

The following old units must remain disabled for current novel production:

- `novel-production-dispatcher-autowatch.timer`
- `novel-production-dispatcher.timer`
- `chatgpt-novel-main-sync.timer`
- `novel-production-dispatcher.service`
- `novel-production-dispatcher-autowatch.service`
- `novel-production-parallel-supervisor.service`

The historical installer `server-integration/install_parallel_control_plane.sh` now only disables these units; it cannot re-enable the old topology.

Current server intake runtime: `scripts/novel_automation/server_batch_intake.py`.
Current policy: `workflow/current/WEB_SERVER_BATCH_POLICY.json`.
