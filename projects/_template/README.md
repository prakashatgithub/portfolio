# Project template

Start a new project with:

```bash
python -m scripts.new_project 08_my_project "My Project" --category "RAG"
```

This copies this folder to `projects/08_my_project/` and fills in the manifest.

| File | Required | What the shell does with it |
|---|---|---|
| `manifest.yaml` | yes | Lists the project in the sidebar and home page; sets title, order, status, video, tags. |
| `idea.md` | no | Rendered as step 2, “The idea”. |
| `metrics.json` | no | Rendered as step 3: `headline` tiles, `tables`, `notes`. |
| `page.py` | no | `render_demo(ctx)` is step 4, “Try it yourself”. Shown only when `status` isn't `coming_soon`. |
| `requirements.txt` | no | Extra packages; add them to the root `requirements.txt` when you integrate. |

Rules of the road:

- Call models only through `ctx.complete(...)` so rate limits, budgets and the kill switch apply.
  If you need another provider or a local model, add a wrapper in `core/` that uses the same `UsageGuard`.
- Keep data files small, or download them at runtime from a public URL.
- Set `uses_llm: true` if the demo spends tokens. The access-code gate is then shown automatically.
- Folders that start with `_` are ignored, except this template, which shows when `SHOW_SAMPLE_PROJECT=true`.
