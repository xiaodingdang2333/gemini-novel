from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

CORE_LIBRARY_NAMES = [
    "03_STRUCTURAL_TROPE_LIBRARY.json",
    "04_WIN_METHOD_LIBRARY.json",
    "05_OPENING_PATTERN_LIBRARY.json",
    "06_HOOK_PATTERN_LIBRARY.json",
    "07_CHARACTER_ENGINE_LIBRARY.json",
    "08_BOOK_SPECIFIC_MECHANISM_LIBRARY.json",
    "09_LIFECYCLE_MODEL_LIBRARY.json",
    "10_MARKET_TREND_INDEX.json",
]

ATOM_HINT_KEYS = {
    "knowledge_role", "pattern", "function", "transfer_rule", "engine", "finding",
    "model", "signal", "rule", "mechanism", "quality_test", "duty", "problem_solved",
}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def discover_knowledge_sources(root: Path) -> list[Path]:
    market = root / "market-kb"
    paths: list[Path] = []
    for name in CORE_LIBRARY_NAMES:
        path = market / name
        if path.is_file():
            paths.append(path)
    incremental = market / "incremental"
    if incremental.is_dir():
        paths.extend(sorted(p for p in incremental.glob("*.json") if p.is_file()))
    books = market / "books"
    if books.is_dir():
        paths.extend(sorted(p for p in books.rglob("BOOK_TEARDOWN.json") if p.is_file()))
    return sorted(set(paths), key=lambda p: p.relative_to(root).as_posix())


def _looks_atomic(value: dict[str, Any]) -> bool:
    return bool(ATOM_HINT_KEYS.intersection(value.keys())) and len(value) <= 40


def _walk_atoms(value: Any, prefix: str = "root") -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    if isinstance(value, dict):
        if _looks_atomic(value):
            out.append((prefix, value))
        for key, child in value.items():
            if key in {"knowledge_atoms", "patterns"} and isinstance(child, list):
                for i, item in enumerate(child):
                    if isinstance(item, dict):
                        out.append((f"{prefix}.{key}[{i}]", item))
                continue
            if isinstance(child, (dict, list)):
                out.extend(_walk_atoms(child, f"{prefix}.{key}"))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            if isinstance(child, (dict, list)):
                out.extend(_walk_atoms(child, f"{prefix}[{i}]"))
    return out


def _book_knowledge_atoms(payload: Any) -> list[tuple[str, dict[str, Any]]]:
    if not isinstance(payload, dict):
        return []
    rows = payload.get("knowledge_atoms")
    if not isinstance(rows, list):
        return []
    return [
        (f"root.knowledge_atoms[{i}]", row)
        for i, row in enumerate(rows)
        if isinstance(row, dict)
    ]


def _knowledge_id(path: Path, locator: str, record: dict[str, Any]) -> str:
    for key in ("knowledge_id", "id", "pattern_id", "model_id"):
        val = str(record.get(key) or "").strip()
        if val:
            return val
    path_key = f"{path.parent.name}_{path.stem}"
    stem = re.sub(r"[^0-9A-Za-z_\-]+", "_", path_key).strip("_") or "KB"
    loc = re.sub(r"[^0-9A-Za-z_\-]+", "_", locator).strip("_")
    return f"AUTO_{stem}_{loc}"


def load_knowledge_entries(root: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    seen_source_ids: set[tuple[str, str]] = set()
    for path in discover_knowledge_sources(root):
        rel = path.relative_to(root).as_posix()
        payload = _read_json(path)
        atoms = _book_knowledge_atoms(payload) if path.name == "BOOK_TEARDOWN.json" else _walk_atoms(payload)
        for locator, record in atoms:
            knowledge_id = _knowledge_id(path, locator, record)
            source_key = (rel, knowledge_id)
            if source_key in seen_source_ids:
                continue
            seen_source_ids.add(source_key)
            knowledge_type = str(record.get("knowledge_type") or record.get("knowledge_role") or path.stem)
            entries.append({
                "knowledge_id": knowledge_id,
                "knowledge_type": knowledge_type,
                "source_ref": rel,
                "locator": locator,
                "record": record,
            })
    entries.sort(key=lambda row: (row["source_ref"], row["knowledge_id"]))
    counts = Counter(row["knowledge_id"] for row in entries)
    duplicates = sorted(kid for kid, count in counts.items() if count > 1)
    if duplicates:
        raise ValueError("market-kb knowledge_id must be globally unique: " + ", ".join(duplicates))
    return entries


def knowledge_inventory(root: Path) -> dict[str, Any]:
    sources = discover_knowledge_sources(root)
    entries = load_knowledge_entries(root)
    digest_lines: list[str] = []
    for path in sources:
        rel = path.relative_to(root).as_posix()
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        digest_lines.append(f"{rel}:{sha}")
    index_snapshot_sha256 = hashlib.sha256("\n".join(digest_lines).encode("utf-8")).hexdigest()
    return {
        "source_file_count": len(sources),
        "knowledge_entry_count": len(entries),
        "index_snapshot_sha256": index_snapshot_sha256,
        "source_refs": [p.relative_to(root).as_posix() for p in sources],
        "knowledge_ids": [row["knowledge_id"] for row in entries],
    }


def _terms(values: list[str]) -> list[str]:
    terms: list[str] = []
    for value in values:
        for token in re.split(r"[\s,，/|;；]+", value.strip()):
            if token and token not in terms:
                terms.append(token)
    return terms


def query_knowledge(root: Path, query_values: list[str], top_n: int = 12) -> list[dict[str, Any]]:
    terms = _terms(query_values)
    scored: list[dict[str, Any]] = []
    for entry in load_knowledge_entries(root):
        text = json.dumps(entry["record"], ensure_ascii=False, sort_keys=True).casefold()
        source = entry["source_ref"].casefold()
        score = 0
        matched: list[str] = []
        for term in terms:
            folded = term.casefold()
            hits = text.count(folded)
            if hits:
                score += min(hits, 5) * 3
                matched.append(term)
            if folded in source:
                score += 2
                if term not in matched:
                    matched.append(term)
        if score > 0:
            scored.append({
                "knowledge_id": entry["knowledge_id"],
                "knowledge_type": entry["knowledge_type"],
                "source_ref": entry["source_ref"],
                "score": score,
                "matched_terms": matched,
            })
    scored.sort(key=lambda row: (-row["score"], row["knowledge_id"], row["source_ref"]))
    return scored[: max(1, top_n)]
