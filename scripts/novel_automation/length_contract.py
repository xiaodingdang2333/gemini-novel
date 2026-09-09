from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class LengthContractError(ValueError):
    """Raised when a predeclared chapter length contract is missing or invalid."""


@dataclass(frozen=True)
class LengthContract:
    measurement: str
    minimum: int
    maximum: int
    source_ref: str
    version: str


@dataclass(frozen=True)
class LengthResult:
    measured: int
    minimum: int
    maximum: int
    measurement: str
    result: str
    reasons: tuple[str, ...]
    body_sha256: str


def chapter_body(text: str) -> str:
    lines = text.splitlines()
    if lines and re.match(r"^\s*#\s+(?:CH\d{3}\b|第[零〇一二三四五六七八九十百千万两0-9]+章)", lines[0], re.IGNORECASE):
        return "\n".join(lines[1:])
    return text


def count_non_whitespace_characters(text: str) -> int:
    return len(re.sub(r"\s+", "", chapter_body(text)))


def count_english_words(text: str) -> int:
    body = chapter_body(text)
    return len(re.findall(r"\b[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\b", body))


def load_length_contract(path: Path, *, provenance: dict[str, Any] | None = None) -> LengthContract:
    if not path.is_file():
        raise LengthContractError(f"LENGTH_CONTRACT_MISSING:{path}")
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".md":
        if not isinstance(provenance, dict) or provenance.get("declared_before_draft") is not True:
            raise LengthContractError(f"LENGTH_CONTRACT_PROVENANCE_UNVERIFIED:{path}")
        match = re.search(r"Target length:\s*([\d,]+)\s*[–-]\s*([\d,]+)\s*English words", raw)
        if not match:
            raise LengthContractError(f"LENGTH_CONTRACT_PROVENANCE_UNVERIFIED:{path}")
        return LengthContract(
            measurement="WORD_COUNT",
            minimum=int(match.group(1).replace(",", "")),
            maximum=int(match.group(2).replace(",", "")),
            source_ref=str(path),
            version="legacy-markdown-target-length",
        )
    try:
        payload: Any = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LengthContractError(f"LENGTH_CONTRACT_INVALID_JSON:{path}:{exc.msg}") from exc
    if not isinstance(payload, dict):
        raise LengthContractError(f"LENGTH_CONTRACT_OBJECT_REQUIRED:{path}")

    measurement = payload.get("measurement")
    minimum = payload.get("minimum")
    maximum = payload.get("maximum")
    version = payload.get("version")
    planned = payload.get("planned_target_length")
    if measurement is None and isinstance(planned, dict):
        measurement = payload.get("legacy_measurement", "BODY_NON_WHITESPACE_CHARACTERS")
        minimum = planned.get("min")
        maximum = planned.get("max")
        version = payload.get("legacy_version", "legacy-planned-target-length")
    if measurement not in {"BODY_NON_WHITESPACE_CHARACTERS", "WORD_COUNT"}:
        raise LengthContractError(f"LENGTH_CONTRACT_MEASUREMENT_INVALID:{measurement}")
    if not isinstance(minimum, int) or minimum < 1:
        raise LengthContractError("LENGTH_CONTRACT_MINIMUM_INVALID")
    if not isinstance(maximum, int) or maximum < minimum:
        raise LengthContractError("LENGTH_CONTRACT_MAXIMUM_INVALID")
    if not isinstance(version, str) or not version:
        raise LengthContractError("LENGTH_CONTRACT_VERSION_MISSING")

    forbidden = {"derived_from_current_body", "current_body_length", "measured_body_length"}
    if forbidden.intersection(payload):
        raise LengthContractError("LENGTH_CONTRACT_DERIVED_FROM_CURRENT_BODY_FORBIDDEN")

    return LengthContract(
        measurement=measurement,
        minimum=minimum,
        maximum=maximum,
        source_ref=str(path),
        version=version,
    )


def validate_length(text: str, contract: LengthContract) -> LengthResult:
    body = chapter_body(text)
    if contract.measurement == "BODY_NON_WHITESPACE_CHARACTERS":
        measured = count_non_whitespace_characters(text)
    elif contract.measurement == "WORD_COUNT":
        measured = count_english_words(text)
    else:  # pragma: no cover - guarded by contract loading
        raise LengthContractError(f"UNSUPPORTED_MEASUREMENT:{contract.measurement}")

    reasons: list[str] = []
    if measured < contract.minimum:
        reasons.append("BELOW_MINIMUM")
    if measured > contract.maximum:
        reasons.append("ABOVE_MAXIMUM")
    return LengthResult(
        measured=measured,
        minimum=contract.minimum,
        maximum=contract.maximum,
        measurement=contract.measurement,
        result="PASS" if not reasons else "BLOCKED",
        reasons=tuple(reasons),
        body_sha256=hashlib.sha256(body.encode("utf-8")).hexdigest(),
    )
