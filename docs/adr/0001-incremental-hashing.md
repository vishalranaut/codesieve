# ADR 0001: SHA-256 Incremental File Indexing Over Full Re-Scans

## Status
Accepted

## Context
Re-parsing thousands of source files on every search query wastes CPU.

## Decision
Persist per-file SHA-256 digests in SQLite and re-parse only modified or newly added files, pruning deleted paths atomically.

## Consequences
Incremental re-indexing scales with the size of the diff rather than total repository size.
