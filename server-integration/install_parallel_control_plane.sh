#!/usr/bin/env bash
set -euo pipefail

REPO="/home/admin/chatgpt-novel-production-system"

if [ "$(id -u)" -ne 0 ]; then
  echo "INSTALL_REQUIRES_ROOT" >&2
  exit 77
fi

if [ -n "$(sudo -u admin -H git -C "$REPO" status --porcelain)" ]; then
  echo "CANONICAL_SOURCE_REPO_DIRTY" >&2
  exit 70
fi

sudo -u admin -H git -C "$REPO" fetch --prune origin
sudo -u admin -H git -C "$REPO" merge --ff-only origin/main

install -m 0755 "$REPO/server-integration/runtime/novel-dispatcher-autowatch" /usr/local/sbin/novel-dispatcher-autowatch
install -m 0755 "$REPO/server-integration/runtime/novel-parallel-supervisor.py" /usr/local/sbin/novel-parallel-supervisor
install -m 0644 "$REPO/server-integration/systemd/novel-production-dispatcher-autowatch.service" /etc/systemd/system/novel-production-dispatcher-autowatch.service
install -m 0644 "$REPO/server-integration/systemd/novel-production-dispatcher-autowatch.timer" /etc/systemd/system/novel-production-dispatcher-autowatch.timer
install -m 0644 "$REPO/server-integration/systemd/novel-production-parallel-supervisor.service" /etc/systemd/system/novel-production-parallel-supervisor.service

systemctl daemon-reload
systemctl disable --now novel-production-dispatcher.timer >/dev/null 2>&1 || true
systemctl disable novel-production-parallel-supervisor.service >/dev/null 2>&1 || true
systemctl reset-failed novel-production-parallel-supervisor.service novel-production-dispatcher-autowatch.service >/dev/null 2>&1 || true
systemctl enable --now novel-production-dispatcher-autowatch.timer

/usr/bin/python3 "$REPO/server-integration/runtime/verify_parallel_control_plane.py"

echo "PARALLEL_CONTROL_PLANE_INSTALLED"
systemctl --no-pager --full status novel-production-dispatcher-autowatch.timer || true
