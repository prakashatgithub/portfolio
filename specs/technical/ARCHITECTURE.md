# Architecture

> Agents read this before every change. Sections marked *(CHG-0001)* describe the design being
> proposed, not code that exists yet.

## 1. Overview
A Python and Streamlit portfolio site. A shell app renders the home page, the admin console and one page
per project. Each project is a folder under `projects/` that the shell discovers. Shared services in
`core/` handle access codes, lockouts, budgets and every call to a language model.

## 2. Project type
`full-stack` (one Python process renders the UI and runs the logic; there is no separate API)

## 3. System context
```
[Browser] --HTTPS--> [Cloudflare] --> [Streamlit app on Railway] --> [Anthropic API]
                                            |
                                            +--> /app/data volume (access codes)
                                            +--> guide snapshot, read-only (CHG-0001)

[guide-build, run offline] --> BLS, O*NET, NCES downloads --> guide snapshot   (CHG-0001)
```
| System | Purpose | Direction |
|--------|---------|-----------|
| Anthropic API | Language model calls | outbound, at run time |
| BLS Occupational Outlook Handbook | Career descriptions, pay, outlook | outbound, build only *(CHG-0001)* |
| O*NET database | Interest ratings per career | outbound, build only *(CHG-0001)* |
| NCES CIP and CIP-SOC crosswalk | Majors, and which careers they relate to | outbound, build only *(CHG-0001)* |

## 4. Technology choices
| Concern | Choice (version) | ADR |
|---------|------------------|-----|
| Language | Python 3.13 | |
| UI | Streamlit 1.68 | ADR-0002 |
| Language model | Anthropic SDK 2.21; model from `ANTHROPIC_MODEL` | ADR-0004 |
| Keyword search | SQLite FTS5 (standard library) *(CHG-0001)* | ADR-0003 |
| Meaning search | fastembed with `BAAI/bge-small-en-v1.5`, on CPU *(CHG-0001)* | ADR-0003 |
| Snapshot storage | One read-only SQLite file *(CHG-0001)* | ADR-0005 |
| Lint, format, types | Ruff, mypy *(CHG-0001)* | |
| Tests | pytest, Streamlit AppTest | |
| Packaging, deploy | Docker on Railway, one replica | |
| CI | GitHub Actions *(CHG-0001)* | |

Do not introduce a new library, framework or service without a change spec or ADR.

## 5. Components and boundaries
| Component | Responsibility | Owns data | Talks to |
|-----------|----------------|-----------|----------|
| app, views | Routing, page layout, admin console | none | core, projects |
| core | Settings, access codes, lockout, usage limits, model calls | access codes, usage counters (memory) | Anthropic API |
| projects/* | One project's page and logic | its own folder | core, through `ProjectContext` only |
| guide *(CHG-0001)* | Find passages, answer, check, match interests | none (reads snapshot) | core, snapshot |
| guide-build *(CHG-0001)* | Download sources, build the snapshot | snapshot | source sites |
| guide-eval *(CHG-0001)* | Run the test set, write `metrics.json` | test set, results | guide |

### How a question is answered *(CHG-0001)*
1. Validate the text (AC-GUIDE-1.4).
2. For a follow-up, include the earlier question and its career or major in the search (AC-GUIDE-1.3).
3. Find candidates by keyword and by meaning, merge the two rankings, keep the best 8 passages (ADR-0003).
4. Send the question and passages to the model with citations on (ADR-0004). The model either answers or
   declines, following BR-GUIDE-1 and BR-GUIDE-3.
5. Check citations and figures in code (BR-GUIDE-2). Drop statements that fail. If nothing cited is left,
   show a decline.
6. Show the answer with its citations.

Interest matches and career pages read the snapshot directly and never call the model, so they are
repeatable (AC-GUIDE-2.4) and free.

## 6. Code layout
```
app.py  core/  views/  scripts/  tests/
projects/01_study_career_guide/        *(CHG-0001)*
  manifest.yaml  idea.md  metrics.json
  page.py            UI only
  guide/
    models.py        Career, Major, Passage, Citation, Answer, Decline
    store.py         reads the snapshot
    search.py        finds passages
    answer.py        prompt, model call, decline
    checks.py        BR-GUIDE-2
    interests.py     BR-GUIDE-6
    embedding.py, text.py
    build/           guide-build, run offline
    eval/            test set and runner
  data/guide.sqlite  snapshot
```
Rules:
- Project folders map 1:1 to `specs/business/<feature>`.
- `page.py` holds no business rules. `guide/` does not import Streamlit.
- Projects never call a model except through `ctx.complete`. The one exception is guide-eval, an offline tool
  that uses `core.llm.send` and prints a cost estimate first.

## 7. Cross-cutting concerns
- **Configuration:** environment variables only, read in `core/config.py`, documented in `.env.example`.
- **Logging:** standard library logging to stdout. Never log visitor text, codes or keys.
- **Error handling:** see BACKEND-SPECIFIC §3.
- **Background work:** none. The snapshot is rebuilt by hand (ADR-0005).

## 8. Environments
| Env | Purpose | Data |
|-----|---------|------|
| local | development | committed snapshot, own `.env` |
| production | live site on Railway | committed snapshot, Railway variables and volume |
