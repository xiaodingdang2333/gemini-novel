from __future__ import annotations

import json
import shlex
import subprocess
from dataclasses import dataclass
from typing import Any, Protocol


REVIEW_CAPABILITY_UNAVAILABLE = "REVIEW_CAPABILITY_UNAVAILABLE"
_RECEIPT_APPROVABLE_BORDERLINE_DIMENSIONS = {"originality_risk", "source_contamination"}


@dataclass(frozen=True)
class SemanticReviewResult:
    status: str
    review_mode: str
    executor: str | None
    dimensions: dict[str, dict[str, Any]]
    receipt_schema_version: str | None = None
    fact_delta: dict[str, list[str]] | None = None
    required_revisions: tuple[str, ...] = ()
    limitation: str | None = None
    receipt_path: str | None = None
    receipt_sha256: str | None = None
    draft_sha256: str | None = None
    owner_approval_status: str | None = None
    owner_approval_scopes: tuple[str, ...] = ()
    approved_borderline_dimensions: tuple[str, ...] = ()


class SemanticReviewer(Protocol):
    def review(self, *, text: str, language: str, profile: str, dimensions: tuple[str, ...]) -> SemanticReviewResult:
        ...


class UnavailableSemanticReviewer:
    def review(self, *, text: str, language: str, profile: str, dimensions: tuple[str, ...]) -> SemanticReviewResult:
        return SemanticReviewResult(
            status="BLOCKED",
            review_mode="UNAVAILABLE",
            executor=None,
            dimensions={name: {"status": "NOT_RUN"} for name in dimensions},
            required_revisions=(REVIEW_CAPABILITY_UNAVAILABLE,),
            limitation="No real semantic review executor is configured. Automatic PASS is forbidden.",
        )


class CommandSemanticReviewer:
    """Invoke a real external reviewer through a strict JSON stdin/stdout contract.

    The command receives one JSON object on stdin with text, language, profile and
    required dimensions. It must return one JSON object matching
    SemanticReviewResult. A timeout, invalid JSON, missing dimensions or a nonzero
    exit never becomes PASS.
    """

    def __init__(self, command: str, *, timeout_seconds: int = 300) -> None:
        if not command.strip():
            raise ValueError("SEMANTIC_REVIEW_COMMAND_EMPTY")
        self.argv = shlex.split(command)
        self.timeout_seconds = timeout_seconds

    def review(self, *, text: str, language: str, profile: str, dimensions: tuple[str, ...]) -> SemanticReviewResult:
        request = {
            "schema_version": "1.0",
            "text": text,
            "language": language,
            "profile": profile,
            "required_dimensions": list(dimensions),
            "fixed_pass_forbidden": True,
        }
        try:
            completed = subprocess.run(
                self.argv,
                input=json.dumps(request, ensure_ascii=False),
                text=True,
                capture_output=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return SemanticReviewResult(
                status="BLOCKED",
                review_mode="COMMAND_ERROR",
                executor=" ".join(self.argv),
                dimensions={name: {"status": "NOT_RUN"} for name in dimensions},
                required_revisions=(f"REVIEW_EXECUTOR_ERROR:{type(exc).__name__}",),
                limitation=str(exc),
            )
        if completed.returncode != 0:
            return SemanticReviewResult(
                status="BLOCKED",
                review_mode="COMMAND_ERROR",
                executor=" ".join(self.argv),
                dimensions={name: {"status": "NOT_RUN"} for name in dimensions},
                required_revisions=(f"REVIEW_EXECUTOR_EXIT:{completed.returncode}",),
                limitation=completed.stderr[-1000:] or "External reviewer exited nonzero.",
            )
        try:
            payload = json.loads(completed.stdout)
            if not isinstance(payload, dict):
                raise ValueError("object required")
            fact_delta = payload.get("fact_delta")
            result = SemanticReviewResult(
                status=str(payload.get("status", "BLOCKED")),
                review_mode=str(payload.get("review_mode", "EXTERNAL_COMMAND")),
                executor=str(payload.get("executor") or " ".join(self.argv)),
                dimensions=dict(payload.get("dimensions") or {}),
                fact_delta=dict(fact_delta) if isinstance(fact_delta, dict) else None,
                required_revisions=tuple(str(x) for x in payload.get("required_revisions", [])),
                limitation=str(payload["limitation"]) if payload.get("limitation") is not None else None,
            )
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            return SemanticReviewResult(
                status="BLOCKED",
                review_mode="INVALID_COMMAND_OUTPUT",
                executor=" ".join(self.argv),
                dimensions={name: {"status": "NOT_RUN"} for name in dimensions},
                required_revisions=("REVIEW_EXECUTOR_INVALID_JSON",),
                limitation=str(exc),
            )
        validation_errors = validate_semantic_result(result, dimensions)
        if validation_errors:
            return SemanticReviewResult(
                status="BLOCKED",
                review_mode=result.review_mode,
                executor=result.executor,
                dimensions=result.dimensions,
                fact_delta=result.fact_delta,
                required_revisions=tuple(dict.fromkeys((*result.required_revisions, *validation_errors))),
                limitation=result.limitation,
            )
        return result


def validate_semantic_result(result: SemanticReviewResult, required_dimensions: tuple[str, ...]) -> list[str]:
    reasons: list[str] = []
    if result.status not in {"PASS", "BLOCKED"}:
        reasons.append("INVALID_SEMANTIC_REVIEW_STATUS")
    missing = [name for name in required_dimensions if name not in result.dimensions]
    if missing:
        reasons.append("SEMANTIC_REVIEW_DIMENSIONS_MISSING")
    if result.status == "PASS":
        if not result.executor or result.review_mode in {"UNAVAILABLE", "COMMAND_ERROR", "INVALID_COMMAND_OUTPUT"}:
            reasons.append("SEMANTIC_PASS_WITHOUT_REAL_EXECUTOR")
        explicit_approved = set(result.approved_borderline_dimensions)
        for name in required_dimensions:
            dimension = result.dimensions.get(name, {})
            dimension_status = dimension.get("status", dimension.get("result"))
            if dimension_status == "PASS":
                continue
            receipt_validated_borderline = (
                dimension_status == "BORDERLINE"
                and result.review_mode == "GIT_REVIEW_RECEIPT"
                and name in _RECEIPT_APPROVABLE_BORDERLINE_DIMENSIONS
            )
            if receipt_validated_borderline or (
                dimension_status == "BORDERLINE" and name in explicit_approved
            ):
                continue
            reasons.append(f"SEMANTIC_DIMENSION_NOT_PASS:{name}")
    return reasons
