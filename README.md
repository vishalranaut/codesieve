# codesieve

Local-first AST-aware code search and structural indexing engine with incremental updates.

## Problem Statement

Plain-text `grep` misses structural intent (symbol kind, cyclomatic complexity, outgoing call graphs) while cloud code-search indexes require uploading proprietary repositories.

## Why This Project Exists

`codesieve` builds a local SQLite-backed AST index with SHA-256 incremental file diffing and a structural query DSL (`kind:`, `min_complexity:`, `calls:`) combined with identifier-split BM25 ranking.

## Key Features

- **AST Symbol & Call Extractor**: Indexes classes, functions, async functions, methods, docstrings, cyclomatic complexity, and outgoing calls.
- **Incremental SHA-256 Indexing**: Skips unchanged files and prunes deleted paths automatically.
- **Structural Query DSL**: Filter by `kind:method`, `min_complexity:5`, `calls:validate` alongside camelCase/snake_case-split terms.

## Architecture Diagram

```mermaid
flowchart LR
    Repo[Source Tree] --> Hash[SHA-256 File Diff]
    Hash -->|Changed| AST[Python AST Symbol & Call Extractor]
    Hash -->|Unchanged| Skip[Skip Reindex]
    AST --> DB[(SQLite Symbol Store)]
    DB --> Query[DSL + Structural BM25 Ranker]
```

## How It Works Internally

`IncrementalCodeIndex.index_directory()` hashes each `.py` file and compares against the `files` table. Modified files are parsed via `ast.parse()` and stored in `symbols`. `search_symbols()` applies structural filters first, then scores remaining candidates with BM25 and symbol-name boosts.

## Technology Stack

- Python 3.12+ (`ast`, `sqlite3`, `hashlib`)

## Quick Start

```bash
PYTHONPATH=src python -m codesieve.cli demo
```

## Installation

```bash
pip install -e .
```

## Configuration

See [`.env.example`](.env.example).

## Usage Examples

```python
from codesieve import IncrementalCodeIndex, search_symbols

idx = IncrementalCodeIndex("codesieve.db")
idx.index_directory("./src")
hits = search_symbols(idx, "kind:function min_complexity:3 validate")
```

## API Reference

- `IncrementalCodeIndex(db_path=":memory:").index_directory(root)`
- `extract_symbols(file_path, source) -> list[SymbolRecord]`
- `search_symbols(index, query, limit=10) -> list[SearchResult]`

## Testing Instructions

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Performance Benchmarks

Measured locally on Python 3.12 (`benchmarks/bench_codesieve.py`, 100 Python modules):

- **Cold index (100 files)**: `854.82 ms`
- **Incremental no-op reindex**: `38.95 ms` (22x faster)
- **Structural DSL search**: `2.77 ms`

## Design Decisions & Engineering Trade-offs

- **SHA-256 incremental indexing** ([ADR 0001](docs/adr/0001-incremental-hashing.md)): Avoids re-parsing unchanged files on large repositories.

## Known Limitations

- Currently parses Python via stdlib `ast`; non-Python languages require Tree-sitter plugin integration.

## Roadmap

- Tree-sitter polyglot symbol extractors (Go, Rust, TypeScript)
- Language Server Protocol (LSP) workspace symbol mode

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
