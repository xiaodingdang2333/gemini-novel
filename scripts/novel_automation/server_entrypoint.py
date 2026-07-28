from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from .novel_dispatcher import run_dispatch_cycle
from .server_git_backend import SubprocessGitBackend


def main() -> int:
    source_repo = Path(os.environ.get("NOVEL_SOURCE_REPO", "/home/admin/chatgpt-novel-production-system"))
    runner_root = Path(os.environ.get("NOVEL_RUNNER_ROOT", "/home/admin/chatgpt-novel-production-system-runner"))
    backend = SubprocessGitBackend(source_repo=source_repo, runner_root=runner_root)
    results = run_dispatch_cycle(backend=backend, runner_root=runner_root)
    print(json.dumps([result.__dict__ for result in results], ensure_ascii=False, indent=2))
    return 1 if any(result.status == "INTERNAL_ERROR" for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
