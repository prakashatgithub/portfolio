# Backend Specifics

> Conventions every service follows. The site has no HTTP API, so contracts are typed Python functions.

## 1. Contracts
- Public functions of a component have type hints and a one-line docstring naming the ACs they serve.
- The shell calls a project only through `render_demo(ctx)`. A project calls the shell only through `ctx`.

## 2. Model calls
- Always `ctx.complete(...)`. It enforces the kill switch, budgets and access-code limits.
- The model comes from settings, not from project code.
- Check why the model stopped before using its output. A refusal becomes a decline.

## 3. Errors
| Situation | What the visitor sees |
|-----------|----------------------|
| Invalid input | What to change, next to the field |
| Limit or budget reached | The message from `DemoLimitError` |
| Model unavailable | "The guide can't answer right now", and interest matches still work |
| Snapshot missing or wrong version | Demo shown as unavailable; the rest of the site works |
| Unexpected | Generic message; details go to the log without visitor text |

Never return `None` to mean failure in new code. Return a typed result or raise a typed error.

## 4. State
- Per-visit state lives in Streamlit session state under keys prefixed with the project slug.
- Usage counters and lockouts are in memory, so production runs one replica.
- Heavy objects (search index, embedding model) load once per process, on first use.

## 5. Offline jobs
| Job | Trigger | Repeatable? | Spec ref |
|-----|---------|-------------|----------|
| guide-build | run by hand to refresh the snapshot | yes, same inputs give the same rows | ADR-0005 |
| guide-eval | run by hand; costs money, prints an estimate first | results vary slightly, date is recorded | US-GUIDE-6 |
