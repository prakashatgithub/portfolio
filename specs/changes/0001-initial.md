# CHG-0001: Build the study and career guide

| Status | Author | Date | Implemented in |
|--------|--------|------|----------------|
| Draft | Prakash (drafted by Claude) | 2026-12-28 | |

## Why
This is the first of seven portfolio projects. It should show that Prakash can ship a question-answering
system that is grounded in sources, measured, and honest about its limits. It is also the first change
made with spec-driven development in this repository.

## What changes
| Spec item | Impact | Notes |
|-----------|--------|-------|
| FEAT-GUIDE: US-GUIDE-1..6, BR-GUIDE-1..9 | add | All acceptance criteria |
| DATA-MODEL: Snapshot, Source, Career, Major, CareerMajor, InterestRating, Passage | add | Read-only data built offline |
| ARCHITECTURE §5: guide, guide-build, guide-eval | add | New components |
| ARCHITECTURE §5: core/llm | modify | Return citations, accept source passages, limit visitor text and passages separately, accept an effort level |
| ARCHITECTURE §5: views/project | modify | "How it was built" section (AC-GUIDE-6.3) |
| ADR-0002 to ADR-0005 | add | Proposed; accepted when this change is approved |
| openapi | none | The site has no HTTP API |

## Removals
None.

## Specs to update
- [ ] business/README.md: set FEAT-GUIDE to `Live`
- [ ] ADR-0002 to ADR-0005: set to `Accepted` on approval
- [ ] SECURITY.md: record measured values beside the NFR targets
- [ ] Mark this change `Implemented`

## Constraints and notes for the implementer
- Build order: linter, type-checker and CI → snapshot build → finding passages → answers and checks →
  interests and career pages → test set and measurement → page text.
- `core/llm.py` counts every character in a request against `MAX_INPUT_CHARS` (8,000) and returns only
  text. Eight passages would exceed that limit, and citations would be lost. Both must change without
  loosening the limit on what a visitor types.
- Depends on pull request 2, which renames project 1's folder to `projects/01_study_career_guide`.
  Merge that first.
- `tests/test_registry.py` asserts that every project is `coming_soon`. Update that assertion when the
  guide goes live.
- Measuring the guide calls a paid model, so it needs an Anthropic API key and is run on demand, never in CI.
- The project stays `in_progress` until the measurement has been run and published (BR-GUIDE-9).
- The walkthrough video is recorded by Prakash after launch and does not block this change.

## Out of scope
- Everything listed as out of scope in FEAT-GUIDE.
- The other six projects.
- Changes to the home page, admin console or access codes.

## Open questions
- TBD: Should the project page show the spec to visitors? Proposed: yes. If no, AC-GUIDE-6.3 and the
  views/project change are dropped.
