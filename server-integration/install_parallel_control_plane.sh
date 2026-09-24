#!/usr/bin/env bash
set -euo pipefail

# Workflow 4.2.0 removed GitHub production-branch polling from current novel production.
# This historical installer is intentionally a one-way deactivation command so an
# accidental invocation cannot resurrect the old autowatch/parallel dispatcher.

if [ "$(id -u)" -ne 0 ]; then
  echo "DEACTIVATION_REQUIRES_ROOT" >&2
  exit 77
fi

systemctl disable --now novel-production-dispatcher-autowatch.timer >/dev/null 2>&1 || true
systemctl disable --now novel-production-dispatcher.timer >/dev/null 2>&1 || true
systemctl disable --now chatgpt-novel-main-sync.timer >/dev/null 2>&1 || true
systemctl stop novel-production-dispatcher.service >/dev/null 2>&1 || true
systemctl stop novel-production-dispatcher-autowatch.service >/dev/null 2>&1 || true
systemctl stop novel-production-parallel-supervisor.service >/dev/null 2>&1 || true
systemctl stop chatgpt-novel-main-sync.service >/dev/null 2>&1 || true
systemctl reset-failed novel-production-dispatcher.service novel-production-dispatcher-autowatch.service novel-production-parallel-supervisor.service >/dev/null 2>&1 || true

echo "PARALLEL_CONTROL_PLANE_DEPRECATED_AND_DISABLED"
echo "CURRENT_ENTRYPOINT=scripts/novel_automation/server_batch_intake.py"
