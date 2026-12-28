# SPEC-STRUCTURE

> Entry point for any AI agent or human working on this project. Read this file first.

## 1. The idea

The product is described by **specs**. Code is generated and maintained from them.

- **Business specs** say *what* the product does and *why*, in plain language. No technology.
- **Technical specs** say *how* it is built: architecture, standards, data, APIs, UI, tests, security.
- **Change specs** say *what is changing now and why*. They are the unit of work.

Business and technical specs are **living documents**: they always describe the current
intended state of the system. Change specs are an **append-only log** of how it got there.

## 2. Project profile

Set these when you start a project. Agents use them to know which docs apply.

| Setting        | Value                      |
|----------------|----------------------------|
| Project type   | `full-stack` |
| API style      | None. The site is a server-rendered Streamlit app with no HTTP API (see `technical/api/openapi.yaml`) |
| Docs in use    | ARCHITECTURE, CODING-STANDARD, DATA-MODEL, BACKEND-SPECIFIC, TESTING-GUIDANCE, SECURITY, FRONTEND-SPECIFIC (full-stack only) |

## 3. Folder layout

```
specs/
  SPEC-STRUCTURE.md       this file
  GLOSSARY.md             domain vocabulary; names here are used verbatim in code
  business/
    README.md             index of features and their IDs
    _TEMPLATE/README.md   copy this to add a feature
    <feature>/README.md   one folder per business capability
  technical/
    ARCHITECTURE.md       system shape, components, chosen technologies
    CODING-STANDARD.md    formatting, naming, patterns, preferred ways of doing things
    DATA-MODEL.md         entities, relationships, constraints, migration rules
    BACKEND-SPECIFIC.md   API conventions (errors, auth, pagination, versioning), services, jobs
    FRONTEND-SPECIFIC.md  UI stack, routing, state, components, accessibility (full-stack only)
    TESTING-GUIDANCE.md   test levels, minimum criteria, regression rules, Definition of Done
    SECURITY.md           authn/authz, roles, data protection, and non-functional requirements
    api/openapi.yaml      the machine-readable API contract (single source for endpoints)
    decisions/NNNN-*.md   Architecture Decision Records (ADRs)
  changes/
    _TEMPLATE.md
    NNNN-<slug>.md        numbered change specs
```

A business feature folder may hold extra files (diagrams, examples, `flows.md`) when
`README.md` alone gets too long. `README.md` stays the entry point.

## 4. IDs and traceability

Every spec item that code depends on has a stable ID. IDs are never reused or renumbered.

| Kind                | Format                     | Example              | Lives in                  |
|---------------------|----------------------------|----------------------|---------------------------|
| Feature             | `FEAT-<AREA>`              | `FEAT-ORDERS`        | business/<feature>        |
| User story          | `US-<AREA>-<n>`            | `US-ORDERS-3`        | business/<feature>        |
| Acceptance criterion| `AC-<AREA>-<n>.<m>`        | `AC-ORDERS-3.2`      | business/<feature>        |
| Business rule       | `BR-<AREA>-<n>`            | `BR-ORDERS-1`        | business/<feature>        |
| Non-functional req. | `NFR-<n>`                  | `NFR-4`              | technical/SECURITY.md     |
| Decision            | `ADR-<nnnn>`               | `ADR-0003`           | technical/decisions       |
| Change              | `CHG-<nnnn>`               | `CHG-0007`           | changes                   |

Rules:
- Tests name the AC they verify, e.g. `test("AC-ORDERS-3.2 rejects empty cart", ...)`.
- Code that implements a business rule references it in a short comment, e.g. `// BR-ORDERS-1`.
- Removed items are marked **Removed in CHG-nnnn** (not deleted) for one release, then deleted.
  This tells agents which code and tests to remove.

## 5. How agents work: the change workflow

All work, including the first build, starts from a change spec.

1. **Read context.** `AGENTS.md`, this file, `GLOSSARY.md`, `technical/ARCHITECTURE.md`,
   `technical/CODING-STANDARD.md`, and every ADR with status `Accepted`.
2. **Read the change spec** `changes/NNNN-*.md` with status `Approved`.
3. **Read the affected specs** it lists (features, data model, API, UI).
4. **Classify impact** for every affected ID: `add`, `modify`, or `remove`.
   Use `git diff` on `specs/` since the last implemented change as a cross-check:
   any spec edit not explained by the change spec is a question for the human, not an instruction.
5. **Plan.** List the files to add, change and delete and the tests to write or update.
   If anything in the specs is ambiguous or contradictory, stop and ask. Do not guess.
6. **Implement** following CODING-STANDARD and the technical docs.
7. **Test** to the Definition of Done in TESTING-GUIDANCE.
8. **Fold back.** Update the living business and technical specs so they describe the new
   state, and set the change spec status to `Implemented` with the commit or PR link.
9. **Record decisions.** Any new technical choice of lasting impact gets an ADR.

## 6. Precedence when documents disagree

1. The `Approved` change spec being implemented (for the parts it changes)
2. Accepted ADRs
3. SECURITY.md
4. Business specs
5. Other technical specs
6. Existing code

Lower items never silently override higher ones. Report the conflict.

## 7. Writing rules for specs

- Business specs use GLOSSARY terms and contain no technology words (no "table", "endpoint", "React").
- One fact lives in one place. Link to it rather than copying it
  (endpoints live in `openapi.yaml`, entities in `DATA-MODEL.md`).
- Prefer lists and tables over prose. Keep each file focused enough to read in a few minutes.
- Mark unknowns explicitly as `TBD:` with a question, so agents stop instead of inventing.
