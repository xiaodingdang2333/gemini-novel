from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


RECEIPT_PREFIX = "HISTORICAL_CONTRACT_STAMP_REPAIR_"


def _git(repo: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(repo), *args], text=True, stderr=subprocess.DEVNULL
    ).strip()


def accepts_historical_contract_hash(
    *, project_root: Path, chapter: str, contract: dict[str, Any], authorization: dict[str, Any]
) -> bool:
    """Accept a creation-time bad 3.1.4 stamp only through an auditable receipt.

    The receipt is not a general legacy escape hatch.  Git must prove that the exact
    current contract was introduced at the cited commit and never modified, and
    that every historical authorization revision carried the receipt's old digest.
    Any missing history, digest edit, contract edit, or receipt mismatch fails closed.
    """
    try:
        if contract.get("workflow_version") != "3.1.4":
            return False
        claimed = contract.get("contract_content_sha256")
        if not isinstance(claimed, str) or authorization.get("authorized_contract_sha256") != claimed:
            return False
        receipt_path = project_root / "提交事务" / f"{RECEIPT_PREFIX}{chapter}.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
        if receipt != {
            "schema_version": "1.0",
            "transaction_type": "HISTORICAL_CONTRACT_STAMP_REPAIR",
            "project_id": contract.get("project_id"),
            "chapter": chapter,
            "source_git_commit": receipt.get("source_git_commit"),
            "contract_ref": f"章节合同/{chapter}_CONTRACT.json",
            "authorization_ref": f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
            "before_contract_content_sha256": claimed,
            "after_canonical_contract_sha256": receipt.get("after_canonical_contract_sha256"),
            "repair_method": "PRESERVE_AUTHORIZED_BYTES_AND_ACCEPT_CREATION_TIME_STAMP",
            "reason": "CREATION_TIME_DERIVED_STAMP_ERROR",
        }:
            return False
        source = str(receipt["source_git_commit"])
        repo = Path(_git(project_root, "rev-parse", "--show-toplevel"))
        contract_path = (project_root / f"章节合同/{chapter}_CONTRACT.json").resolve()
        authorization_path = (project_root / f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json").resolve()
        contract_rel = contract_path.relative_to(repo).as_posix()
        authorization_rel = authorization_path.relative_to(repo).as_posix()
        first_contract = _git(repo, "log", "--diff-filter=A", "--reverse", "--format=%H", "--", contract_rel).splitlines()
        all_contract = _git(repo, "log", "--format=%H", "--", contract_rel).splitlines()
        if first_contract != [source] or all_contract != [source]:
            return False
        if _git(repo, "show", f"{source}:{contract_rel}").encode() + b"\n" != contract_path.read_bytes():
            # git show strips the final newline in text mode; tolerate a file with none.
            if _git(repo, "show", f"{source}:{contract_rel}").encode() != contract_path.read_bytes():
                return False
        auth_revisions = _git(repo, "log", "--format=%H", "--", authorization_rel).splitlines()
        if not auth_revisions:
            return False
        # Pre-authorization existed in some early 3.1.4 production chains, and
        # snapshot-fingerprint corrections could legitimately touch it later.
        # Every committed authorization version, including the one visible when
        # the contract was created, must preserve the same contract digest.
        revisions = list(dict.fromkeys([source, *auth_revisions]))
        for revision in revisions:
            historical_auth = json.loads(_git(repo, "show", f"{revision}:{authorization_rel}"))
            if historical_auth.get("authorized_contract_sha256") != claimed:
                return False
        from scripts.novel_automation.prewrite_integrity import canonical_contract_sha256

        return receipt["after_canonical_contract_sha256"] == canonical_contract_sha256(contract)
    except (OSError, ValueError, KeyError, json.JSONDecodeError, subprocess.SubprocessError):
        return False
