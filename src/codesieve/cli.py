"""CLI for CodeSieve."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .ast_index import IncrementalCodeIndex
from .search import search_symbols


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="codesieve")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health")
    demo_p = sub.add_parser("demo")
    demo_p.add_argument("--root", default=str(Path(__file__).resolve().parent))
    args = parser.parse_args(argv)
    if args.cmd == "health":
        print(json.dumps({"status": "ok", "service": "codesieve"}))
        return 0
    if args.cmd == "demo":
        idx = IncrementalCodeIndex()
        stats = idx.index_directory(args.root)
        hits = search_symbols(idx, "kind:function complexity", limit=5)
        print(json.dumps({
            "index_stats": stats,
            "top_hits": [{"name": h.symbol.name, "complexity": h.symbol.complexity, "score": round(h.score, 3)} for h in hits],
        }, indent=2))
        idx.close()
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
