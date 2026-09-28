from __future__ import annotations

from typing import Any


def valid_quality_priority_length_exception(bundle: dict[str, Any], prose_sha256: str) -> bool:
    """Return True only for an exact-text, human-approved, quality-first length exception."""
    numeric = bundle.get("numeric") if isinstance(bundle, dict) else None
    exception = numeric.get("quality_priority_length_exception") if isinstance(numeric, dict) else None
    if not isinstance(exception, dict):
        return False
    return all([
        exception.get("result") == "PASS",
        exception.get("exact_formal_sha256") == prose_sha256,
        exception.get("human_approved") is True,
        exception.get("machine_issued") is False,
        bool(exception.get("semantic_review_pass")),
        bool(exception.get("rejected_padding_options")),
        bool(exception.get("quality_degradation_risk")),
    ])
