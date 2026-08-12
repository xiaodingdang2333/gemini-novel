#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "scripts" / "novel_quality_runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

from market_kb_retrieval_common import knowledge_inventory, query_knowledge  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministically traverse and query all structured market-kb knowledge.")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--query", action="append", default=[])
    parser.add_argument("--top", type=int, default=12)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    payload = {"inventory": knowledge_inventory(root)}
    if args.query:
        payload["hits"] = query_knowledge(root, args.query, args.top)
    elif not args.inventory:
        parser.error("use --inventory and/or --query")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
