# Instructions for AI coding agents

This project is built with spec-driven development.

**Before doing anything, read `specs/SPEC-STRUCTURE.md` and follow it.**

Rules that always apply:
- The specs in `specs/` are the source of truth. If code and specs disagree, the specs win
  unless a change spec says otherwise; flag the mismatch instead of silently "fixing" either.
- Work is driven by change specs in `specs/changes/`. Do not add features that no spec asks for.
- Never undo an accepted decision in `specs/technical/decisions/` without a new ADR.
- A change is not done until it meets the Definition of Done in
  `specs/technical/TESTING-GUIDANCE.md`, including updating the living specs.
