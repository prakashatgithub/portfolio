# ADR-0002: One spec tree for the whole site

| Status | Date | Change |
|--------|------|--------|
| Accepted | 2026-12-28 | CHG-0001 |

## Context
The repository holds one site with seven projects. They share the shell, the budgets and the deployment, but
each is built separately.

## Decision
Keep a single `specs/` tree at the repository root. Each project is one feature folder with its own area ID
(this one is `GUIDE`), and each project's first build is its own change spec.

## Alternatives considered
- A `specs/` tree inside each project folder: architecture, security and coding rules would be copied seven
  times and drift apart.

## Consequences
- Shared rules are written once. Change numbers run across the whole site.
- The technical specs must say which project a rule applies to when it isn't general.
