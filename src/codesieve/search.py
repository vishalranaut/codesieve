"""Structural + lexical query planner for CodeSieve."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .ast_index import IncrementalCodeIndex, SymbolRecord

_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _split_ident(text: str) -> list[str]:
    # Split camelCase and snake_case
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return [t for part in _TOKEN_RE.findall(spaced.lower()) for t in part.split("_") if t]


@dataclass(frozen=True)
class SearchResult:
    symbol: SymbolRecord
    score: float


def search_symbols(index: IncrementalCodeIndex, query: str, *, limit: int = 10) -> list[SearchResult]:
    """Search symbols supporting DSL filters: kind:<k>, min_complexity:<n>, calls:<fn>."""
    if limit <= 0:
        return []
    kind_filter: str | None = None
    min_complexity = 0
    calls_filter: str | None = None
    free_terms: list[str] = []

    for tok in query.split():
        if tok.startswith("kind:"):
            kind_filter = tok.split(":", 1)[1]
        elif tok.startswith("min_complexity:"):
            min_complexity = int(tok.split(":", 1)[1])
        elif tok.startswith("calls:"):
            calls_filter = tok.split(":", 1)[1]
        else:
            free_terms.extend(_split_ident(tok))

    candidates = [
        s for s in index.all_symbols()
        if (kind_filter is None or s.kind == kind_filter)
        and s.complexity >= min_complexity
        and (calls_filter is None or calls_filter in s.calls)
    ]
    if not candidates:
        return []
    if not free_terms:
        return [SearchResult(s, float(s.complexity)) for s in sorted(candidates, key=lambda x: x.complexity, reverse=True)[:limit]]

    docs_tokens = [
        _split_ident(f"{s.name} {s.docstring} {' '.join(s.calls)}")
        for s in candidates
    ]
    n_docs = len(docs_tokens)
    df: Counter[str] = Counter()
    for toks in docs_tokens:
        for t in set(toks):
            df[t] += 1

    scored: list[SearchResult] = []
    for sym, toks in zip(candidates, docs_tokens):
        tf = Counter(toks)
        score = 0.0
        name_toks = set(_split_ident(sym.name))
        for qt in free_terms:
            if tf[qt] == 0:
                continue
            idf = math.log(1.0 + (n_docs - df[qt] + 0.5) / (df[qt] + 0.5))
            boost = 2.0 if qt in name_toks else 1.0
            score += idf * (1.0 + math.log(tf[qt])) * boost
        if score > 0:
            scored.append(SearchResult(sym, score))

    scored.sort(key=lambda r: r.score, reverse=True)
    return scored[:limit]
