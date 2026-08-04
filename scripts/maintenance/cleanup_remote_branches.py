from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API_ROOT = "https://api.github.com"


class GitHubClient:
    def __init__(self, token: str) -> None:
        self.token = token

    def request(self, method: str, path: str) -> tuple[Any, dict[str, str], int]:
        request = urllib.request.Request(
            API_ROOT + path,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "novel-branch-lifecycle",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = response.read()
                data = json.loads(raw.decode("utf-8")) if raw else None
                return data, dict(response.headers.items()), response.status
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            if exc.code in (404, 422) and method == "DELETE":
                return None, dict(exc.headers.items()), exc.code
            raise RuntimeError(f"GitHub API {method} {path} failed: {exc.code} {raw}") from exc

    def paged(self, path: str) -> list[dict[str, Any]]:
        separator = "&" if "?" in path else "?"
        page = 1
        rows: list[dict[str, Any]] = []
        while True:
            data, _, _ = self.request("GET", f"{path}{separator}per_page=100&page={page}")
            if not isinstance(data, list):
                raise RuntimeError(f"Expected list from {path}")
            rows.extend(data)
            if len(data) < 100:
                return rows
            page += 1


def parse_time(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def registered_production_branches(registry_path: Path) -> set[str]:
    if not registry_path.is_file():
        raise RuntimeError(f"Project registry missing: {registry_path}")
    payload = json.loads(registry_path.read_text(encoding="utf-8-sig"))
    branches: set[str] = set()
    for project in payload.get("projects", []):
        if not isinstance(project, dict) or project.get("project_status") != "ACTIVE_PRODUCTION":
            continue
        branch = project.get("production_branch")
        if isinstance(branch, str) and branch.strip():
            branches.add(branch.strip())
    return branches


def main() -> None:
    parser = argparse.ArgumentParser(description="Delete ended task branches while preserving main, active registered production branches and open-PR heads.")
    parser.add_argument("--repo", required=True, help="owner/repository")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--grace-minutes", type=int, default=30)
    parser.add_argument("--closed-head", default="")
    parser.add_argument("--closed-head-repo", default="")
    parser.add_argument("--keep", action="append", default=[])
    parser.add_argument("--registry", default="workflow/PROJECT_REGISTRY.json")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required")
    client = GitHubClient(token)

    repo_data, _, _ = client.request("GET", f"/repos/{args.repo}")
    default_branch = repo_data["default_branch"]
    branches = client.paged(f"/repos/{args.repo}/branches?")
    open_pulls = client.paged(f"/repos/{args.repo}/pulls?state=open&")

    open_heads = {
        item["head"]["ref"]
        for item in open_pulls
        if item.get("head", {}).get("repo")
        and item["head"]["repo"].get("full_name") == args.repo
    }
    registered_production = registered_production_branches(Path(args.registry))
    keep = {default_branch, *args.keep, *open_heads, *registered_production}
    now = dt.datetime.now(dt.timezone.utc)

    result: dict[str, Any] = {
        "schema_version": "1.1",
        "repository": args.repo,
        "execute": args.execute,
        "default_branch": default_branch,
        "registered_active_production_branches": sorted(registered_production),
        "open_pull_request_heads": sorted(open_heads),
        "branches_before": sorted(item["name"] for item in branches),
        "kept": [],
        "deleted": [],
        "would_delete": [],
        "skipped_grace": [],
        "skipped_protected": [],
        "failed": [],
    }

    direct_closed = (
        args.closed_head
        if args.closed_head_repo == args.repo and args.closed_head not in keep
        else ""
    )

    for branch in branches:
        name = branch["name"]
        if name in keep:
            result["kept"].append(name)
            continue
        if branch.get("protected"):
            result["skipped_protected"].append(name)
            continue

        immediate = name == direct_closed
        if not immediate:
            commit_sha = branch["commit"]["sha"]
            commit, _, _ = client.request("GET", f"/repos/{args.repo}/commits/{commit_sha}")
            committed_at = parse_time(commit["commit"]["committer"]["date"])
            age_minutes = (now - committed_at).total_seconds() / 60
            if age_minutes < args.grace_minutes:
                result["skipped_grace"].append({"branch": name, "age_minutes": round(age_minutes, 2)})
                continue

        if not args.execute:
            result["would_delete"].append(name)
            continue

        encoded = urllib.parse.quote(name, safe="")
        try:
            _, _, status = client.request("DELETE", f"/repos/{args.repo}/git/refs/heads/{encoded}")
            result["deleted"].append({"branch": name, "status": status})
        except Exception as exc:  # fail closed but continue collecting all failures
            result["failed"].append({"branch": name, "error": str(exc)})

    result["result"] = "PASS" if not result["failed"] else "PARTIAL_FAILURE"
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\n")
    if result["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
