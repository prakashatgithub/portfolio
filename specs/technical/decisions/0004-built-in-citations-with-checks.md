# ADR-0004: Use the model's built-in citations, then check them in code

| Status | Date | Change |
|--------|------|--------|
| Proposed | 2026-12-28 | CHG-0001 |

## Context
Asking a model to type its own reference numbers lets it cite something that doesn't exist or doesn't match.

## Decision
Send passages as Anthropic `search_result` blocks with citations on, one sentence per text block. The API then
returns the exact text each citation refers to. Code checks citations and figures before anything is shown
(BR-GUIDE-2).

## Alternatives considered
- Reference numbers written by the model: needs parsing and allows invented references.
- A second model call to check each live answer: doubles cost and waiting time. Used in measurement only.

## Consequences
- A citation can't point to text we didn't send, but it can still support a statement poorly. NFR-2 measures that.
- The guide depends on an Anthropic feature. Using another provider would need its own citation step.
- `core/llm.py` must return citations as well as text.
