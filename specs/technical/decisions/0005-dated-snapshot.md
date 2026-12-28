# ADR-0005: Ship a dated snapshot of the sources

| Status | Date | Change |
|--------|------|--------|
| Accepted | 2026-12-28 | CHG-0001 |

## Context
The sources change about once a year. Fetching them live would make answers slow, unrepeatable and dependent on
other sites. Published measurements only mean something against known data.

## Decision
Build one read-only SQLite file offline from the official downloads, commit it, and show its date. Refresh it by
hand, and rerun the measurements each time.

## Alternatives considered
- Live calls to source APIs: slower, needs more keys, and results can change between runs.
- Building at deploy time: a source outage would block a deployment.

## Consequences
- The repository carries one binary file. If it passes 40 MB, move it to a GitHub release.
- Data can be up to a year old, and the page says how old.
