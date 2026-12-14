# Architecture Overview

```mermaid
flowchart LR
    Repo[Source Tree] --> Hash[SHA-256 File Diff]
    Hash -->|Changed| AST[Python AST Symbol & Call Extractor]
    Hash -->|Unchanged| Skip[Skip Reindex]
    AST --> DB[(SQLite Symbol Store)]
    DB --> Query[DSL + Structural BM25 Ranker]
```
