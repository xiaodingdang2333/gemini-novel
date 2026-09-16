from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from .git_backend import BranchSnapshot, GitBackendError, assert_safe_branch_name
from .project_identity import ProjectIdentityError, is_batch_style_branch
from .project_registry_lifecycle import RETIREMENT_TYPES, validate_lifecycle_receipt, validate_registry_snapshot


class SubprocessGitBackend:
    PROJECT_WORKTREE_MARKER = "novel-project-worktree.json"

    RECEIPT_ONLY_NAMES = {
        "AUTOMATION_STATUS.json",
        "BATCH_VALIDATION_RESULT.json",
        "LAST_FAILURE.json",
        "LAST_RUN.json",
        "WEB_REVIEW_QUEUE.json",
    }
    AUTOMATION_AUDIT_PREFIXES = (
        "AI_TEXTURE_SCAN_",
        "ISOLATED_CODEX_REVIEW_",
    )
    AUTOMATION_METADATA_NAMES = {
        "QUALITY_REVIEW_STATE.json",
        "PROJECT_REQUIREMENTS_EFFECTIVE.json",
    }
    _FORMAL_CHAPTER_RE = re.compile(r"^CH\d{3}_.+\.md$")

    def __init__(self, *, source_repo: Path, runner_root: Path, remote: str = "origin") -> None:
        self.source_repo = source_repo.resolve()
        self.runner_root = runner_root.resolve()
        self.remote = remote
        self.worktrees_root = self.runner_root / "worktrees"
        self.max_worktrees_per_runner = max(1, int(os.environ.get("NOVEL_MAX_WORKTREES_PER_PROJECT", "1")))
        self.min_free_gib_for_worktree = float(os.environ.get("NOVEL_MIN_FREE_GIB_FOR_WORKTREE", "5"))
        self.max_runner_mib = max(128, int(os.environ.get("NOVEL_MAX_RUNNER_MIB", "1024")))

    def _git(self, *args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.setdefault("GIT_TERMINAL_PROMPT", "0")
        result = subprocess.run(
            ["git", "-c", "core.quotePath=false", *args], cwd=str(cwd or self.source_repo), env=env,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if check and result.returncode != 0:
            raise GitBackendError(f"GIT_COMMAND_FAILED:{' '.join(args)}:{result.stderr.strip()}")
        return result

    def fetch(self) -> None:
        self._git("fetch", "--prune", self.remote)

    def list_candidate_branches(self) -> list[str]:
        """Read the dispatcher control plane from the fetched origin/main tree."""
        import json

        if not (self.source_repo / ".git").exists():
            return []
        registry_ref = f"{self.remote}/main:workflow/PROJECT_REGISTRY.json"
        shown = self._git("show", registry_ref, check=False)
        if shown.returncode != 0:
            raise GitBackendError(f"REGISTRY_READ_FAILED:{registry_ref}:{shown.stderr.strip()}")
        try:
            registry = json.loads(shown.stdout)
        except ValueError as exc:
            raise GitBackendError(f"REGISTRY_READ_FAILED:{registry_ref}:{exc}") from exc
        try:
            validate_registry_snapshot(registry)
        except ProjectIdentityError as exc:
            raise GitBackendError(f"REGISTRY_CONTROL_PLANE_INVALID:{exc}") from exc
        self.audit_registry_production_identity_drift(registry)
        branches: list[str] = []
        for project in registry.get("projects", []):
            if not isinstance(project, dict) or project.get("project_status") != "ACTIVE_PRODUCTION":
                continue
            branch = project.get("production_branch")
            if not isinstance(branch, str) or not branch.strip() or is_batch_style_branch(branch):
                continue
            assert_safe_branch_name(branch)
            ref = f"{self.remote}/{branch}"
            if self._git("rev-parse", "--verify", ref, check=False).returncode == 0:
                branches.append(branch)
        return sorted(set(branches))

    def audit_registry_production_identity_drift(self, registry: dict | None = None) -> None:
        """Fail before discovery when a remote branch proves a hidden production identity."""
        import json

        if registry is None:
            shown = self._git("show", f"{self.remote}/main:workflow/PROJECT_REGISTRY.json")
            registry = json.loads(shown.stdout)
        rows = {
            row.get("project_id"): row for row in registry.get("projects", [])
            if isinstance(row, dict) and isinstance(row.get("project_id"), str)
        }
        refs = self._git(
            "for-each-ref", "--format=%(refname:strip=3)", f"refs/remotes/{self.remote}/novel/"
        ).stdout.splitlines()
        for branch in refs:
            if not branch or is_batch_style_branch(branch):
                continue
            assert_safe_branch_name(branch)
            tree = self._git(
                "ls-tree", "-r", "--name-only", f"{self.remote}/{branch}", "--", "novels",
                check=False,
            )
            if tree.returncode != 0:
                continue
            manifests = [path for path in tree.stdout.splitlines() if path.endswith("/工程元数据/AUTOMATION_MANIFEST.json")]
            for manifest_path in manifests:
                manifest_show = self._git("show", f"{self.remote}/{branch}:{manifest_path}", check=False)
                if manifest_show.returncode != 0:
                    continue
                try:
                    manifest = json.loads(manifest_show.stdout)
                except ValueError:
                    continue
                if not isinstance(manifest, dict) or manifest.get("project_status") != "ACTIVE_PRODUCTION":
                    continue
                if manifest.get("branch_role") != "PRODUCTION" or manifest.get("production_branch") != branch:
                    continue
                project_id = manifest.get("project_id")
                project_path = manifest.get("project_path")
                if not isinstance(project_id, str) or not isinstance(project_path, str):
                    continue
                state_path = f"{project_path}/工程元数据/PROJECT_STATE.json"
                state_show = self._git("show", f"{self.remote}/{branch}:{state_path}", check=False)
                if state_show.returncode != 0:
                    continue
                try:
                    state = json.loads(state_show.stdout)
                except ValueError:
                    continue
                if state.get("project_id") != project_id or state.get("production_branch") != branch or state.get("branch") != branch:
                    continue
                row = rows.get(project_id)
                if not row or row.get("project_status") != "ACTIVE_PRODUCTION" or row.get("production_branch") != branch:
                    if row and self._is_valid_retirement(row, project_id, branch):
                        continue
                    raise GitBackendError(f"REGISTRY_PRODUCTION_IDENTITY_DRIFT:{project_id}:{branch}")
        # Registered active branches are checked here before per-project work starts.
        for project_id, row in rows.items():
            if row.get("project_status") != "ACTIVE_PRODUCTION":
                continue
            branch = row.get("production_branch")
            if not isinstance(branch, str) or self._git("rev-parse", "--verify", f"{self.remote}/{branch}", check=False).returncode:
                raise GitBackendError(f"ACTIVE_PRODUCTION_BRANCH_MISSING:{project_id}:{branch}")

    def _is_valid_retirement(self, row: dict, project_id: str, branch: str) -> bool:
        """Prove archive/deactivate against its immutable pre-transition main snapshot."""
        import json

        if row.get("project_status") != "INACTIVE_ARCHIVED_IN_MAIN" or row.get("production_branch") is not None:
            return False
        receipt_ref = row.get("lifecycle_transition_receipt_ref")
        if not isinstance(receipt_ref, str):
            return False
        shown = self._git("show", f"{self.remote}/main:{receipt_ref}", check=False)
        if shown.returncode:
            return False
        try:
            receipt = json.loads(shown.stdout)
            expected_sha = receipt.get("expected_main_sha") if isinstance(receipt, dict) else None
            if not isinstance(expected_sha, str) or not expected_sha:
                return False
            validate_lifecycle_receipt(
                receipt, project_id, "ACTIVE_PRODUCTION", "INACTIVE_ARCHIVED_IN_MAIN", expected_sha,
                receipt_ref=receipt_ref, transition_types=RETIREMENT_TYPES, production_branch=branch,
            )
            if self._git("merge-base", "--is-ancestor", expected_sha, f"{self.remote}/main", check=False).returncode:
                return False
            old_registry_show = self._git("show", f"{expected_sha}:workflow/PROJECT_REGISTRY.json", check=False)
            if old_registry_show.returncode:
                return False
            old_registry = json.loads(old_registry_show.stdout)
            old_rows = [
                old for old in old_registry.get("projects", []) if isinstance(old, dict)
                and old.get("project_id") == project_id
            ]
            return len(old_rows) == 1 and old_rows[0].get("project_status") == "ACTIVE_PRODUCTION" and old_rows[0].get("production_branch") == branch
        except (ValueError, ProjectIdentityError):
            return False

    def candidate_project_id(self, branch: str) -> str | None:
        import json

        shown = self._git("show", f"{self.remote}/main:workflow/PROJECT_REGISTRY.json", check=False)
        if shown.returncode != 0:
            return None
        try:
            registry = json.loads(shown.stdout)
        except ValueError:
            return None
        matches = [
            project for project in registry.get("projects", [])
            if isinstance(project, dict)
            and project.get("project_status") == "ACTIVE_PRODUCTION"
            and project.get("production_branch") == branch
        ]
        return matches[0].get("project_id") if len(matches) == 1 else None

    def _worktree_path(self, project_id: str) -> Path:
        safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in project_id)
        return self.worktrees_root / safe

    def _runner_size_bytes(self) -> int:
        total = 0
        if not self.runner_root.exists():
            return 0
        for root, _dirs, files in os.walk(self.runner_root):
            base = Path(root)
            for name in files:
                try:
                    total += (base / name).lstat().st_size
                except OSError:
                    continue
        return total

    def _path_in_use(self, path: Path) -> bool:
        proc = Path("/proc")
        if os.name != "posix" or not proc.is_dir():
            return False
        target = path.resolve()
        for row in proc.iterdir():
            if not row.name.isdigit():
                continue
            try:
                cwd = Path(os.readlink(row / "cwd")).resolve()
            except OSError:
                continue
            if cwd == target or target in cwd.parents:
                return True
        return False

    def _registered_worktree_entries(self) -> list[dict[str, str]]:
        """Return every registered git worktree across the repository."""
        self._git("worktree", "prune", cwd=self.source_repo)
        shown = self._git("worktree", "list", "--porcelain", cwd=self.source_repo)
        entries: list[dict[str, str]] = []
        current: dict[str, str] = {}
        for line in shown.stdout.splitlines() + [""]:
            if not line.strip():
                if current.get("worktree"):
                    entries.append(current)
                current = {}
                continue
            key, _, value = line.partition(" ")
            if key in {"worktree", "HEAD", "branch"}:
                current[key] = value.strip()
            elif key == "detached":
                current["detached"] = "true"
        return entries

    def _worktree_git_dir(self, worktree: Path) -> Path | None:
        shown = self._git("rev-parse", "--git-dir", cwd=worktree, check=False)
        if shown.returncode != 0 or not shown.stdout.strip():
            return None
        raw = Path(shown.stdout.strip())
        return raw if raw.is_absolute() else (worktree / raw).resolve()

    def _read_project_worktree_marker(self, worktree: Path) -> dict | None:
        import json

        git_dir = self._worktree_git_dir(worktree)
        if git_dir is None:
            return None
        marker = git_dir / self.PROJECT_WORKTREE_MARKER
        if not marker.is_file():
            return None
        try:
            payload = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return payload if isinstance(payload, dict) else None

    def _write_project_worktree_marker(self, *, worktree: Path, branch: str) -> None:
        import json

        git_dir = self._worktree_git_dir(worktree)
        if git_dir is None:
            raise GitBackendError(f"PROJECT_WORKTREE_MARKER_GITDIR_MISSING:{worktree}")
        aliases = sorted(self._project_worktree_aliases(branch))
        payload = {
            "schema_version": "1.0",
            "production_branch": branch,
            "project_id": self.candidate_project_id(branch),
            "aliases": aliases,
        }
        (git_dir / self.PROJECT_WORKTREE_MARKER).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def _project_worktree_aliases(self, branch: str) -> set[str]:
        """Names used to recognize legacy/manual worktrees for this project."""
        import json

        aliases: set[str] = set()
        suffix = branch.split("/", 1)[-1].strip()
        if suffix:
            aliases.add(suffix)
        registry = self._git("show", f"{self.remote}/main:workflow/PROJECT_REGISTRY.json", check=False)
        if registry.returncode != 0:
            return aliases
        try:
            payload = json.loads(registry.stdout)
        except ValueError:
            return aliases
        row = next((
            item for item in payload.get("projects", [])
            if isinstance(item, dict) and item.get("production_branch") == branch
        ), None)
        if not isinstance(row, dict):
            return aliases
        for key in ("project_id", "title"):
            value = row.get(key)
            if isinstance(value, str) and value.strip():
                aliases.add(value.strip())
        manifest_ref = row.get("manifest_ref")
        if isinstance(manifest_ref, str) and manifest_ref:
            shown = self._git("show", f"{self.remote}/{branch}:{manifest_ref}", check=False)
            if shown.returncode == 0:
                try:
                    manifest = json.loads(shown.stdout)
                except ValueError:
                    manifest = {}
                for value in manifest.get("worktree_aliases", []) if isinstance(manifest, dict) else []:
                    if isinstance(value, str) and value.strip():
                        aliases.add(value.strip())
        return aliases

    @staticmethod
    def _path_matches_aliases(path: Path, aliases: set[str]) -> bool:
        text = str(path).casefold()
        return any(len(alias.strip()) >= 3 and alias.casefold() in text for alias in aliases)

    def _project_worktree_matches(
        self, *, branch: str, expected_worktree: Path
    ) -> list[Path]:
        aliases = self._project_worktree_aliases(branch)
        expected = expected_worktree.resolve()
        remote_head = self._git("rev-parse", f"{self.remote}/{branch}", check=False).stdout.strip()

        # A detached legacy/manual worktree can have an arbitrary path and no marker.
        # Treat exact-HEAD equality as project identity only when that HEAD belongs to
        # exactly one active production branch; otherwise branch identity is ambiguous.
        unique_project_head = False
        if remote_head:
            import json
            shown = self._git("show", f"{self.remote}/main:workflow/PROJECT_REGISTRY.json", check=False)
            if shown.returncode == 0:
                try:
                    registry = json.loads(shown.stdout)
                except ValueError:
                    registry = {}
                same_head = []
                for row in registry.get("projects", []) if isinstance(registry, dict) else []:
                    if not isinstance(row, dict) or row.get("project_status") != "ACTIVE_PRODUCTION":
                        continue
                    candidate = row.get("production_branch")
                    if not isinstance(candidate, str) or not candidate:
                        continue
                    ref = self._git("rev-parse", f"{self.remote}/{candidate}", check=False)
                    if ref.returncode == 0 and ref.stdout.strip() == remote_head:
                        same_head.append(candidate)
                unique_project_head = same_head == [branch]

        matches: list[Path] = []
        control_plane = (self.runner_root / "control-plane").resolve()
        for entry in self._registered_worktree_entries():
            worktree = Path(entry["worktree"]).resolve()
            if worktree == self.source_repo or worktree == control_plane:
                continue
            marker = self._read_project_worktree_marker(worktree)
            marker_branch = marker.get("production_branch") if isinstance(marker, dict) else None
            attached = entry.get("branch") == f"refs/heads/{branch}"
            detached_exact_head = (
                marker is None
                and unique_project_head
                and entry.get("detached") == "true"
                and entry.get("HEAD") == remote_head
            )
            if (
                worktree == expected
                or marker_branch == branch
                or attached
                or detached_exact_head
                or self._path_matches_aliases(worktree, aliases)
            ):
                matches.append(worktree)
        return sorted(set(matches), key=lambda item: str(item))

    def _reconcile_global_project_worktree_limit(
        self, *, branch: str, expected_worktree: Path
    ) -> None:
        """Enforce one worktree per novel across the entire git repository.

        Production stops whenever a duplicate is detected. Clean, idle duplicates
        are removed automatically, but the current run still fails with a retryable
        block so cleanup and production never happen in the same transaction. Dirty
        or in-use duplicates are preserved and block non-retryably.
        """
        expected = expected_worktree.resolve()
        duplicates = [p for p in self._project_worktree_matches(branch=branch, expected_worktree=expected) if p != expected]
        if not duplicates:
            return

        removed: list[Path] = []
        blocked: list[tuple[str, Path, str]] = []
        for worktree in duplicates:
            if self._path_in_use(worktree):
                blocked.append(("IN_USE", worktree, ""))
                continue
            status = self._git("status", "--porcelain", cwd=worktree, check=False)
            if status.returncode != 0:
                blocked.append(("STATUS_FAILED", worktree, status.stderr.strip()))
                continue
            if status.stdout.strip():
                blocked.append(("DIRTY", worktree, status.stdout.strip().replace("\n", "|")))
                continue
            removed_cp = self._git("worktree", "remove", "--force", str(worktree), cwd=self.source_repo, check=False)
            if removed_cp.returncode != 0:
                blocked.append(("REMOVE_FAILED", worktree, removed_cp.stderr.strip()))
                continue
            removed.append(worktree)

        self._git("worktree", "prune", cwd=self.source_repo, check=False)
        if blocked:
            reason, path, detail = blocked[0]
            extra = f":{detail}" if detail else ""
            raise GitBackendError(
                f"PROJECT_WORKTREE_DUPLICATE_{reason}_PRESERVED:{branch}:{path}{extra}"
            )
        if removed:
            paths = ",".join(str(p) for p in removed)
            raise GitBackendError(
                f"PROJECT_WORKTREE_DUPLICATES_CLEANED_RETRY_REQUIRED:{branch}:{len(removed)}:{paths}"
            )

    def _registered_runner_worktrees(self) -> list[Path]:
        self._git("worktree", "prune", cwd=self.source_repo)
        shown = self._git("worktree", "list", "--porcelain", cwd=self.source_repo)
        root = self.worktrees_root.resolve()
        paths: list[Path] = []
        for line in shown.stdout.splitlines():
            if not line.startswith("worktree "):
                continue
            worktree = Path(line[len("worktree "):]).resolve()
            if worktree == self.source_repo:
                continue
            try:
                worktree.relative_to(root)
            except ValueError:
                continue
            paths.append(worktree)
        return paths

    def _reconcile_worktree_quota(self, *, expected_worktree: Path) -> None:
        """Keep exactly one disposable worktree cache inside one project runner.

        A runner root is already scoped to one production branch by the parallel
        supervisor. Any additional registered worktree under that same runner is
        stale duplication. Clean duplicates may be removed; dirty or in-use
        duplicates fail closed so potentially valuable work is never discarded.
        """
        self.worktrees_root.mkdir(parents=True, exist_ok=True)
        expected = expected_worktree.resolve()

        removed_duplicates: list[Path] = []
        for worktree in self._registered_runner_worktrees():
            if worktree == expected:
                continue
            if self._path_in_use(worktree):
                raise GitBackendError(f"WORKTREE_QUOTA_IN_USE_PRESERVED:{worktree}")
            status = self._git("status", "--porcelain", cwd=worktree, check=False)
            if status.returncode != 0:
                raise GitBackendError(f"WORKTREE_QUOTA_STATUS_FAILED:{worktree}:{status.stderr.strip()}")
            if status.stdout.strip():
                raise GitBackendError(f"WORKTREE_QUOTA_DIRTY_PRESERVED:{worktree}")
            self._git("worktree", "remove", "--force", str(worktree), cwd=self.source_repo)
            removed_duplicates.append(worktree)

        self._git("worktree", "prune", cwd=self.source_repo)
        if removed_duplicates:
            paths = ",".join(str(p) for p in removed_duplicates)
            raise GitBackendError(
                f"WORKTREE_QUOTA_DUPLICATES_CLEANED_RETRY_REQUIRED:{len(removed_duplicates)}:{paths}"
            )
        registered = {p.resolve() for p in self._registered_runner_worktrees()}
        for child in list(self.worktrees_root.iterdir()):
            if child.resolve() in registered:
                continue
            if child.is_dir() and not any(child.iterdir()):
                child.rmdir()
                continue
            raise GitBackendError(f"WORKTREE_QUOTA_ORPHAN_PRESERVED:{child}")

        registered = self._registered_runner_worktrees()
        if len(registered) > self.max_worktrees_per_runner:
            raise GitBackendError(
                f"WORKTREE_QUOTA_EXCEEDED:{len(registered)}>{self.max_worktrees_per_runner}:{self.runner_root}"
            )

    def _assert_new_worktree_capacity(self) -> None:
        probe = self.runner_root if self.runner_root.exists() else self.runner_root.parent
        probe.mkdir(parents=True, exist_ok=True)
        usage = shutil.disk_usage(probe)
        free_gib = usage.free / (1024 ** 3)
        if free_gib < self.min_free_gib_for_worktree:
            raise GitBackendError(
                f"WORKTREE_DISK_GUARD:free_gib={free_gib:.2f}:required={self.min_free_gib_for_worktree:.2f}"
            )
        runner_mib = self._runner_size_bytes() / (1024 ** 2)
        if runner_mib > self.max_runner_mib:
            raise GitBackendError(
                f"RUNNER_QUOTA_EXCEEDED:runner_mib={runner_mib:.1f}:max_mib={self.max_runner_mib}:{self.runner_root}"
            )

    def _enforce_runner_size_after_prepare(self, *, worktree: Path) -> None:
        runner_mib = self._runner_size_bytes() / (1024 ** 2)
        if runner_mib <= self.max_runner_mib:
            return
        status = self._git("status", "--porcelain", cwd=worktree, check=False)
        if status.returncode == 0 and not status.stdout.strip() and not self._path_in_use(worktree):
            self._git("worktree", "remove", "--force", str(worktree), cwd=self.source_repo, check=False)
            self._git("worktree", "prune", cwd=self.source_repo, check=False)
        raise GitBackendError(
            f"RUNNER_QUOTA_EXCEEDED_AFTER_PREPARE:runner_mib={runner_mib:.1f}:max_mib={self.max_runner_mib}:{self.runner_root}"
        )

    def _rebuild_clean_cached_worktree(self, *, worktree: Path, remote_ref: str) -> None:
        """Replace a clean disposable runner cache with the current remote branch.

        Dispatcher worktrees are caches, never sources of authority. A branch can be
        intentionally recreated after a lifecycle transition, so a clean cached
        worktree may legitimately have a history that can no longer fast-forward to
        the remote. In that case rebuild the cache. Dirty caches fail closed because
        they may contain uncommitted automation output worth preserving.
        """
        dirty = self._git("status", "--porcelain", cwd=worktree).stdout
        if dirty.strip():
            raise GitBackendError(f"CACHED_WORKTREE_DIVERGED_DIRTY:{worktree}")
        self._git("worktree", "remove", "--force", str(worktree), cwd=self.source_repo)
        self._git("worktree", "prune", cwd=self.source_repo)
        worktree.parent.mkdir(parents=True, exist_ok=True)
        self._git("worktree", "add", "--detach", str(worktree), remote_ref, cwd=self.source_repo)

    def prepare_worktree(self, *, branch: str, project_id: str) -> BranchSnapshot:
        assert_safe_branch_name(branch)
        self.worktrees_root.mkdir(parents=True, exist_ok=True)
        worktree = self._worktree_path(project_id)
        remote_ref = f"{self.remote}/{branch}"
        self._git("rev-parse", remote_ref)
        self._reconcile_global_project_worktree_limit(branch=branch, expected_worktree=worktree)
        self._reconcile_worktree_quota(expected_worktree=worktree)
        if (worktree / ".git").exists():
            dirty = self._git("status", "--porcelain", cwd=worktree).stdout
            self._git("fetch", self.remote, cwd=worktree)
            current_branch = self._git("branch", "--show-current", cwd=worktree).stdout.strip()
            if current_branch not in {"", branch}:
                raise GitBackendError(f"WORKTREE_BRANCH_MISMATCH:{worktree}:{current_branch}:{branch}")
            can_fast_forward = self._git(
                "merge-base", "--is-ancestor", "HEAD", remote_ref,
                cwd=worktree, check=False,
            )
            if can_fast_forward.returncode == 0:
                if dirty.strip():
                    raise GitBackendError(f"CACHED_WORKTREE_DIRTY_PRESERVED:{worktree}")
                self._git("merge", "--ff-only", remote_ref, cwd=worktree)
            elif can_fast_forward.returncode == 1:
                if dirty.strip():
                    raise GitBackendError(f"CACHED_WORKTREE_DIVERGED_DIRTY:{worktree}")
                self._rebuild_clean_cached_worktree(worktree=worktree, remote_ref=remote_ref)
            else:
                raise GitBackendError(f"WORKTREE_ANCESTRY_CHECK_FAILED:{worktree}:{can_fast_forward.stderr.strip()}")
        elif worktree.exists() and any(worktree.iterdir()):
            raise GitBackendError(f"WORKTREE_PATH_NOT_EMPTY:{worktree}")
        else:
            self._assert_new_worktree_capacity()
            worktree.parent.mkdir(parents=True, exist_ok=True)
            self._git("worktree", "add", "--detach", str(worktree), remote_ref)
        self._write_project_worktree_marker(worktree=worktree, branch=branch)
        self._reconcile_global_project_worktree_limit(branch=branch, expected_worktree=worktree)
        self._reconcile_worktree_quota(expected_worktree=worktree)
        self._enforce_runner_size_after_prepare(worktree=worktree)
        actual = self._git("rev-parse", "HEAD", cwd=worktree).stdout.strip()
        return BranchSnapshot(branch=branch, commit=actual, worktree=worktree)

    def current_remote_commit(self, branch: str) -> str:
        assert_safe_branch_name(branch)
        self.fetch()
        return self._git("rev-parse", f"{self.remote}/{branch}").stdout.strip()

    def current_main_commit(self) -> str:
        self.fetch()
        return self._git("rev-parse", f"{self.remote}/main").stdout.strip()

    def assert_branch_contains_latest_main(self, *, snapshot: BranchSnapshot) -> str:
        main_commit = self.current_main_commit()
        result = self._git("merge-base", "--is-ancestor", main_commit, snapshot.commit, cwd=snapshot.worktree, check=False)
        if result.returncode == 1:
            raise GitBackendError(f"PRODUCTION_BRANCH_NOT_SYNCED_WITH_MAIN:{snapshot.branch}:{main_commit}:{snapshot.commit}")
        if result.returncode != 0:
            raise GitBackendError(f"MAIN_ANCESTRY_CHECK_FAILED:{result.stderr.strip()}")
        return main_commit

    @classmethod
    def is_automation_output_path(cls, raw_path: str) -> bool:
        """Classify paths written by the dispatcher, without hiding web-authored evidence."""
        path = Path(raw_path)
        name = path.name
        parts = path.parts
        if name in cls.RECEIPT_ONLY_NAMES:
            return True
        if "audits" in parts and any(name.startswith(prefix) for prefix in cls.AUTOMATION_AUDIT_PREFIXES):
            return True
        if name in cls.AUTOMATION_METADATA_NAMES and "工程元数据" in parts:
            return True
        if name == "PROJECT_STATE.json" and "工程元数据" in parts:
            return True
        if name == "CHAPTER_EVIDENCE_BUNDLE.json" and "evidence" in parts:
            return True
        if "正文" in parts and cls._FORMAL_CHAPTER_RE.fullmatch(name):
            return True
        return False

    @classmethod
    def is_automation_only_commit(cls, *, subject: str, changed_paths: list[str]) -> bool:
        # Formal prose and project state are only skipped when the dispatcher itself
        # authored the commit. A user commit touching the same paths remains a
        # business input and cannot silently bypass validation.
        return (
            subject.startswith("automation(")
            and bool(changed_paths)
            and all(cls.is_automation_output_path(path) for path in changed_paths)
        )

    def business_source_commit(self, *, snapshot: BranchSnapshot) -> str:
        """Walk past exact dispatcher output commits to the last web/business commit."""
        commit = snapshot.commit
        while True:
            parent = self._git("rev-parse", f"{commit}^", check=False)
            if parent.returncode != 0:
                return commit
            changed = self._git("diff-tree", "--no-commit-id", "--name-only", "-r", commit).stdout.splitlines()
            subject = self._git("show", "-s", "--format=%s", commit).stdout.strip()
            if not self.is_automation_only_commit(subject=subject, changed_paths=changed):
                return commit
            commit = parent.stdout.strip()

    def commit_and_push(self, *, snapshot: BranchSnapshot, message: str, expected_remote_commit: str) -> str | None:
        worktree = snapshot.worktree
        status = self._git("status", "--porcelain", cwd=worktree).stdout
        if not status.strip():
            return None
        remote_now = self.current_remote_commit(snapshot.branch)
        if remote_now != expected_remote_commit or remote_now != snapshot.commit:
            raise GitBackendError(f"REMOTE_ADVANCED_RETRY_REQUIRED:{snapshot.branch}:{snapshot.commit}:{remote_now}")
        self._git("add", "--", "novels", "automation", "workflow/PROJECT_REGISTRY.json", cwd=worktree)
        staged = self._git("diff", "--cached", "--quiet", cwd=worktree, check=False)
        if staged.returncode == 0:
            return None
        if staged.returncode != 1:
            raise GitBackendError(f"GIT_STAGED_DIFF_FAILED:{staged.stderr.strip()}")
        self._git("commit", "-m", message, cwd=worktree)
        output_commit = self._git("rev-parse", "HEAD", cwd=worktree).stdout.strip()
        self._git("push", self.remote, f"HEAD:{snapshot.branch}", cwd=worktree)
        return output_commit

    def fast_forward_main_from_snapshot(self, *, snapshot: BranchSnapshot, expected_main_commit: str) -> str:
        self.fetch()
        main_now = self._git("rev-parse", f"{self.remote}/main").stdout.strip()
        if main_now != expected_main_commit:
            raise GitBackendError(f"MAIN_ADVANCED_RETRY_REQUIRED:{expected_main_commit}:{main_now}:{snapshot.branch}")
        head = self._git("rev-parse", "HEAD", cwd=snapshot.worktree).stdout.strip()
        ancestor = self._git("merge-base", "--is-ancestor", main_now, head, cwd=snapshot.worktree, check=False)
        if ancestor.returncode == 1:
            raise GitBackendError(f"MAIN_FAST_FORWARD_REQUIRED_BUT_DIVERGED:{snapshot.branch}:{main_now}:{head}")
        if ancestor.returncode != 0:
            raise GitBackendError(f"MAIN_FAST_FORWARD_CHECK_FAILED:{ancestor.stderr.strip()}")
        self._git("push", self.remote, "HEAD:main", cwd=snapshot.worktree)
        return head
