"""AST symbol extractor, cyclomatic complexity estimator, and incremental SQLite index."""
from __future__ import annotations

import ast
import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SymbolRecord:
    file_path: str
    name: str
    kind: str  # function | async_function | class | method
    lineno: int
    end_lineno: int
    complexity: int
    calls: tuple[str, ...]
    docstring: str


def _complexity(node: ast.AST) -> int:
    c = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp)):
            c += 1
        elif isinstance(child, ast.BoolOp):
            c += max(0, len(child.values) - 1)
    return c


def _extract_calls(node: ast.AST) -> tuple[str, ...]:
    found: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            if isinstance(child.func, ast.Name):
                found.add(child.func.id)
            elif isinstance(child.func, ast.Attribute):
                found.add(child.func.attr)
    return tuple(sorted(found))


def extract_symbols(file_path: str, source: str) -> list[SymbolRecord]:
    tree = ast.parse(source, filename=file_path)
    symbols: list[SymbolRecord] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self._class_stack: list[str] = []

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            symbols.append(SymbolRecord(
                file_path=file_path,
                name=node.name,
                kind="class",
                lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno) or node.lineno,
                complexity=1,
                calls=(),
                docstring=ast.get_docstring(node) or "",
            ))
            self._class_stack.append(node.name)
            self.generic_visit(node)
            self._class_stack.pop()

        def _visit_fn(self, node: ast.FunctionDef | ast.AsyncFunctionDef, is_async: bool) -> None:
            kind = "method" if self._class_stack else ("async_function" if is_async else "function")
            qual = f"{self._class_stack[-1]}.{node.name}" if self._class_stack else node.name
            symbols.append(SymbolRecord(
                file_path=file_path,
                name=qual,
                kind=kind,
                lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno) or node.lineno,
                complexity=_complexity(node),
                calls=_extract_calls(node),
                docstring=ast.get_docstring(node) or "",
            ))

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._visit_fn(node, False)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._visit_fn(node, True)

    Visitor().visit(tree)
    return symbols


class IncrementalCodeIndex:
    """SQLite-backed incremental AST symbol index."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._conn = sqlite3.connect(str(db_path))
        self._conn.execute("CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, sha256 TEXT NOT NULL)")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS symbols (
                file_path TEXT NOT NULL,
                name TEXT NOT NULL,
                kind TEXT NOT NULL,
                lineno INTEGER NOT NULL,
                end_lineno INTEGER NOT NULL,
                complexity INTEGER NOT NULL,
                calls_json TEXT NOT NULL,
                docstring TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def index_directory(self, root: str | Path) -> dict[str, int]:
        root_path = Path(root)
        indexed = 0
        skipped = 0
        seen: set[str] = set()

        for py_file in sorted(root_path.rglob("*.py")):
            rel = str(py_file.relative_to(root_path)).replace("\\", "/")
            seen.add(rel)
            raw = py_file.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            row = self._conn.execute("SELECT sha256 FROM files WHERE path = ?", (rel,)).fetchone()
            if row and row[0] == sha:
                skipped += 1
                continue

            try:
                syms = extract_symbols(rel, raw.decode("utf-8", errors="replace"))
            except SyntaxError:
                continue

            self._conn.execute("DELETE FROM symbols WHERE file_path = ?", (rel,))
            self._conn.execute("INSERT OR REPLACE INTO files (path, sha256) VALUES (?, ?)", (rel, sha))
            for s in syms:
                self._conn.execute(
                    "INSERT INTO symbols VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (s.file_path, s.name, s.kind, s.lineno, s.end_lineno, s.complexity, json.dumps(s.calls), s.docstring),
                )
            indexed += 1

        # Remove deleted files
        existing = {r[0] for r in self._conn.execute("SELECT path FROM files").fetchall()}
        removed = 0
        for stale in existing - seen:
            self._conn.execute("DELETE FROM files WHERE path = ?", (stale,))
            self._conn.execute("DELETE FROM symbols WHERE file_path = ?", (stale,))
            removed += 1

        self._conn.commit()
        return {"indexed": indexed, "skipped": skipped, "removed": removed}

    def all_symbols(self) -> list[SymbolRecord]:
        rows = self._conn.execute(
            "SELECT file_path, name, kind, lineno, end_lineno, complexity, calls_json, docstring FROM symbols"
        ).fetchall()
        return [
            SymbolRecord(r[0], r[1], r[2], r[3], r[4], r[5], tuple(json.loads(r[6])), r[7])
            for r in rows
        ]

    def close(self) -> None:
        self._conn.close()
