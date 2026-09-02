# Parallel Dispatcher Control Plane

This directory is the repository authority for the server scheduler that watches GitHub production branches, validates active books in parallel, and serializes all FULL promotion writes.

## Authoritative topology

When the parallel control plane is installed, exactly one periodic scheduler is enabled:

`novel-production-dispatcher-autowatch.timer` → `novel-production-dispatcher-autowatch.service` → `novel-production-parallel-supervisor.service`

The legacy `novel-production-dispatcher.timer` remains a fallback unit only and MUST be disabled while the parallel control plane is active.

## Two-phase execution

1. Each active production book is validated in `BLOCKED_ONLY` mode, with bounded parallelism.
2. A book is promotion-ready only when the remote exact status is BLOCKED solely by `PROMOTION_DISABLED_BY_MODE`.
3. Promotion acquires a global promotion lock, synchronizes the production branch with latest main, and runs the canonical dispatcher in `FULL` mode.
4. Promotion writes are therefore serialized even while other books continue validation.

This scheduler does not create prose, revise prose, or synthesize Web semantic PASS evidence. In Web-origin sessions it is limited to deterministic validation, quality-extension execution, isolated-review duties already authorized by the current workflow, and exact promotion/evidence binding.

## Machine-output contract

`scripts/novel_automation/server_entrypoint.py` owns stdout as a single JSON document. Any nested human-readable stdout is quarantined to stderr.

The parallel supervisor treats invalid dispatcher JSON as infrastructure failure. As a defense against a future post-side-effect protocol regression, it may reconcile such a failure only when the remote status proves the exact same source commit is PASS, has no blockers, and advanced `formal_until`.

## Deployment and drift control

Install/update only with:

`sudo bash server-integration/install_parallel_control_plane.sh`

The installer ff-only updates the canonical repository, copies exact repository runtime bytes to `/usr/local/sbin` and `/etc/systemd/system`, disables the direct dispatcher timer, and enables the autowatch timer.

Every autowatch/supervisor start runs `server-integration/runtime/verify_parallel_control_plane.py`. A byte mismatch or timer activation mismatch fails closed as `INFRASTRUCTURE_CONFIG_DRIFT`.

Do not hand-edit `/usr/local/sbin/novel-*` or these systemd units.
