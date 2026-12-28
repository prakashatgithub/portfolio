# Coding Standard

## 1. Formatting and linting
- Ruff formats and lints, with zero warnings. mypy passes on new code in `core/` and `projects/`.
- Ruff and mypy arrive with CHG-0001. Reformat only files a change touches.
- Max line length 120. UTF-8, LF line endings.

## 2. Naming
| Thing | Convention | Example |
|-------|------------|---------|
| Modules, functions, variables | snake_case | `find_passages` |
| Classes | PascalCase | `Passage` |
| Constants | UPPER_SNAKE | `MAX_QUESTION_CHARS` |
| Project folders | `NN_snake_case` | `01_study_career_guide` |
| Data tables and columns | snake_case, singular table | `career.pay_year` |

Domain names come from GLOSSARY.md, spelled the same way.

## 3. Preferred patterns
- Keep UI, business rules and data access in separate modules (ARCHITECTURE §6).
- Business rules cite their ID: `# BR-GUIDE-2`.
- Dataclasses for domain objects. Validate at the boundary and trust inside.
- Pass dependencies in (store, model caller) so tests can replace them.
- Dates are ISO 8601.

## 4. Things to avoid
- No module-level work that slows start-up.
- No `Any` or `type: ignore` without a reason in a comment.
- No commented-out code. No TODO without a change ID (`TODO(CHG-0002)`).
- No new dependency without checking ARCHITECTURE §4.
- No secrets or real personal data in code, tests or fixtures.

## 5. Comments and docs
- Comment *why*, not *what*. Public functions get a one-line docstring.

## 6. Git
- One change spec per branch and PR. Branch `chg-<nnnn>-<slug>`, or the branch an agent session is assigned.
- Commit messages: `<type>(<scope>): <summary> [CHG-nnnn]`, types: feat, fix, refactor, test, docs, chore.
