# Testing Guidance

## 1. Test levels
| Level | What | Tools | Where |
|-------|------|-------|-------|
| Unit | Business rules and pure logic | pytest | `tests/` |
| Integration | Finding passages and answering, on a small snapshot with a fake model | pytest | `tests/` |
| Data | The committed snapshot meets DATA-MODEL §3 | pytest | `tests/` |
| UI | Screens and their states | Streamlit AppTest | `tests/` |
| Quality | The guide on the test set, with the real model | guide-eval | on demand, not CI |

Automated tests never call a paid model or the network.

## 2. Traceability
- Every AC has at least one test whose docstring or name starts with its ID, e.g.
  `test_ac_guide_2_3_requires_an_interest_area`.
- Every BR has unit tests for the rule and its boundaries.
- A script lists each AC with its tests, and CI fails if one has none.

## 3. Minimum criteria (every change)
- All affected ACs covered by passing tests, including each stated failure path.
- Input validation: missing, too long, wrong type.
- Line coverage on changed code ≥ 80%; overall coverage does not drop.

## 4. In-depth criteria
- BR-GUIDE-2: figures written in different ways ($93,600 / 93,600 / $93.6K), a real figure cited to the wrong
  passage, an invented citation, and an answer with no citations.
- AC-GUIDE-5.3 and 5.4: a fixed set of at least 10 messages each, run with the real model in guide-eval.

## 5. The test set
- At least 100 questions: 60 answerable, 20 the sources don't cover, 10 off-topic, 10 follow-ups.
- Each answerable question names the passages that answer it. Prakash spot-checks at least 20.
- A quarter is held back and not looked at while tuning. Results are reported for both parts.
- Keyword-only, meaning-only and combined search are compared on the same questions (ADR-0003).
- Support (NFR-2) is judged by a second model prompt. A sample of 30 judgements is checked by hand, and
  the agreement rate is published.

## 6. Regression
- The full suite runs on every PR and must be green to merge.
- Each bug fix adds a test that fails before the fix, named `REG-<issue>`.
- Do not delete or weaken a test unless the change spec removes or modifies its AC.

## 7. Definition of Done
- [ ] Every AC in scope is implemented and has a passing test named with its ID
- [ ] Formatter, linter and type-checker pass with no new warnings
- [ ] Full test suite green; coverage rules in §3 met
- [ ] DATA-MODEL.md matches the code
- [ ] Living business and technical specs updated to the new state
- [ ] New lasting decisions recorded as ADRs
- [ ] For FEAT-GUIDE: guide-eval has been run and `metrics.json` holds its real output
- [ ] Change spec status set to `Implemented` with PR link
