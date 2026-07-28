from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


REVIEW_CAPABILITY_UNAVAILABLE = "REVIEW_CAPABILITY_UNAVAILABLE"


@dataclass(frozen=True)
class SemanticReviewResult:
    status: str
    review_mode: str
    executor: str | None
    dimensions: dict[str, dict[str, Any]]
    required_revisions: tuple[str, ...] = ()
    limitation: str | None = None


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


def validate_semantic_result(result: SemanticReviewResult, required_dimensions: tuple[str, ...]) -> list[str]:
    reasons: list[str] = []
    if result.status not in {"PASS", "BLOCKED"}:
        reasons.append("INVALID_SEMANTIC_REVIEW_STATUS")
    missing = [name for name in required_dimensions if name not in result.dimensions]
    if missing:
        reasons.append("SEMANTIC_REVIEW_DIMENSIONS_MISSING")
    if result.status == "PASS":
        if not result.executor or result.review_mode in {"UNAVAILABLE", "FIXED_PASS", "STATIC_PASS"}:
            reasons.append("SEMANTIC_PASS_WITHOUT_REAL_EXECUTOR")
        for name in required_dimensions:
            if result.dimensions.get(name, {}).get("status") != "PASS":
                reasons.append(f"SEMANTIC_DIMENSION_NOT_PASS:{name}")
    return reasons
