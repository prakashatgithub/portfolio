# ADR-0001: Use spec-driven development

| Status | Date | Change |
|--------|------|--------|
| Accepted | 2026-12-28 | CHG-0001 |

## Context
Code is written largely by AI agents. Without a written source of truth, agents re-derive
intent from code, drift from what the product owner wants, and undo earlier choices.

## Decision
Specs in `specs/` are the source of truth. All work starts from a numbered change spec, and
every change updates the living business and technical specs (see SPEC-STRUCTURE).

## Alternatives considered
- Code plus tickets only: intent is scattered and hard for agents to load.
- Git diffs of specs only: show what changed but not why, and cannot express removals clearly.

## Consequences
- Agents must read specs before coding and update them after.
- Spec review becomes part of code review.
