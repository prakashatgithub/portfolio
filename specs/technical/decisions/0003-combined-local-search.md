# ADR-0003: Combine keyword and meaning search, on our own server

| Status | Date | Change |
|--------|------|--------|
| Proposed | 2026-12-28 | CHG-0001 |

## Context
Students write "work with animals" while sources say "veterinary technologists". Keyword search misses that, and
meaning search can miss exact names. The sources are a few thousand passages at most, and hosting must stay
under $20 a month.

## Decision
Search the snapshot two ways, SQLite FTS5 for keywords and `bge-small-en-v1.5` embeddings (MIT licence, about
67 MB) through fastembed for meaning, and merge the rankings with reciprocal rank fusion. Compare all passages
directly in memory; no vector database.

## Alternatives considered
- A hosted embedding service: a second vendor, key and bill, and student questions go to one more company.
- A vector database: another service to run, with no benefit at this size.
- Putting the whole Handbook in every request: far beyond the budget per answer.
- Keyword search only: kept as the baseline in the measurements. If combined search doesn't beat it, simplify.

## Consequences
- The embedding model is downloaded when the image is built, so the image grows by a few hundred MB.
- Changing the embedding model means rebuilding the snapshot.
