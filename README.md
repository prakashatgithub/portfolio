# Prakash Sathiyamoorthy · AI Portfolio

A Python + Streamlit portfolio shell for **themodelportfolio.dev**. The home page shows my background and
experience; the sidebar lists the seven AI projects. Each project is a self-contained folder
that the shell discovers automatically, so finishing a project means dropping its folder into `projects/`
and pushing.

```
app.py                 # entry point: routing, sidebar, site-wide lockout check
content/profile.yaml   # résumé content for the home page (edit freely)
core/                  # shared services
  config.py            #   settings from environment variables only
  registry.py          #   discovers projects/<folder>/manifest.yaml
  context.py           #   ProjectContext passed to each project's render_demo(ctx)
  llm.py               #   guarded Anthropic client (limits, budgets, usage accounting)
  auth.py              #   admin sessions and recruiter access-code gate
  totp.py              #   Google Authenticator verification (single-use codes)
  lockout.py           #   3 bad codes -> IP + session blocked for 5 minutes
  access_codes.py      #   16-character recruiter codes (hashed at rest)
  usage.py             #   per-IP rate limit, daily token and $ budget, kill switch
  ui.py                #   theme and shared HTML components
views/                 # home, project template, admin console
projects/
  _template/           # working sample project, copy this to start a new one
  01_study_career_guide/ … 07_scan_illness_detection/   # "coming soon" stubs
scripts/
  enroll_totp.py       # create the admin secret and QR code
  new_project.py       # scaffold a new project from the template
tests/
```

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                       # fill in values; .env is git-ignored
python -m scripts.enroll_totp              # scan the QR with Google Authenticator, paste the secret into .env
set -a && source .env && set +a
python -m scripts.fetch_embedding_model    # 67 MB search model for the study guide
streamlit run app.py
pytest
```

Open http://localhost:8501. The admin console is at http://localhost:8501/admin (it isn't linked anywhere).
Set `SHOW_SAMPLE_PROJECT=true` to see the sample project as a live page.

## Adding a project

```bash
python -m scripts.new_project 08_my_project "My Project" --category "RAG"
```

Or replace one of the existing stub folders. Each project page follows the same four steps, and the shell renders
them from these files:

| Step | Source |
|---|---|
| 1. Watch the walkthrough | `youtube_url` in `manifest.yaml` |
| 2. The idea | `idea.md` |
| 3. The numbers | `metrics.json` (`headline` tiles, `tables`, `notes`) |
| 4. Try it yourself | `render_demo(ctx)` in `page.py` |

Set `status: live` when the demo is ready, and `uses_llm: true` if it spends tokens (the access-code gate then
appears automatically). Call models only through `ctx.complete(...)` so every safeguard applies.
See [`projects/_template/README.md`](projects/_template/README.md) for the full contract.

## Security model

| Safeguard | How it works |
|---|---|
| Admin console | `/admin`, unlisted. Needs a 6-digit Google Authenticator code (TOTP, `pyotp`). Each code is accepted once, so it can't be replayed. Sessions last `ADMIN_SESSION_MINUTES`. |
| Lockout | 3 wrong codes (admin or access code) block the visitor's IP **and** browser session from the whole site for 5 minutes. The state is in memory, so a restart clears it. |
| Recruiter access codes | Generated in the admin console: 16 characters, uppercase letters and digits without look-alikes, with a label, an expiry and an optional token cap. Only a SHA-256 hash is stored. You can revoke any code and see its uses and tokens. |
| Demo budget | Per-IP calls per hour, a daily token budget and a daily $ budget across all visitors, an input length cap, and a global and per-project kill switch in the admin console. |
| Secrets | Only from environment variables. `.env` is git-ignored, and `.env.example` documents every variable. |

Rotate the authenticator from the admin console (Security tab) or with `python -m scripts.enroll_totp`, then update
`ADMIN_TOTP_SECRET` in Railway.

## Deploy: Railway + Cloudflare + GoDaddy

**1. Railway**
1. In Railway, create **New Project → Deploy from GitHub repo** and pick `prakashatgithub/portfolio`. Railway builds the
   `Dockerfile` (see `railway.json`; the health check is `/_stcore/health`).
2. Under **Variables**, add everything from `.env.example`, at least `ADMIN_TOTP_SECRET` and `ANTHROPIC_API_KEY`.
3. Under **Volumes**, add a volume mounted at `/app/data` so recruiter codes survive redeploys.
   (`ACCESS_CODES_FILE` defaults to `data/access_codes.json`, which is inside it.)
4. Keep **one replica**. Lockouts, rate limits and usage counters are in memory, per process.
5. Under **Settings → Networking**, click **Generate Domain** to test, then **Custom Domain** and enter
   `themodelportfolio.dev` (and `www.themodelportfolio.dev` if you want it). Railway shows a CNAME target like
   `xxxx.up.railway.app`, and sometimes a TXT record for verification.

**2. Cloudflare (free plan) in front of the GoDaddy domain**
1. In Cloudflare, **Add a site** → `themodelportfolio.dev` → Free plan. Cloudflare gives you two nameservers.
2. In GoDaddy, go to **My Products → themodelportfolio.dev → DNS → Nameservers → Change → "I'll use my own"**,
   and enter the two Cloudflare nameservers. Propagation usually takes minutes, sometimes a few hours.
3. In Cloudflare **DNS**, add:
   - `CNAME  @    xxxx.up.railway.app` (proxied, orange cloud; Cloudflare flattens the apex CNAME)
   - `CNAME  www  xxxx.up.railway.app` (proxied)
   - any TXT record Railway asked for (DNS only)
4. **SSL/TLS → Overview**: set the mode to **Full (strict)**. `.dev` domains are HTTPS-only, so this is required.
5. Optional hardening: **Security → Bots → Bot Fight Mode** on, and a rate-limiting rule on `/admin`.

With Cloudflare in front, the app reads the real visitor IP from `CF-Connecting-IP` (`TRUST_PROXY_HEADERS=true`).
Once the custom domain works, remove the public `*.up.railway.app` domain in Railway so nobody can reach the app
around Cloudflare and spoof that header.

**Cost:** the Railway Hobby plan plus usage for one small container is typically around $5–10 a month. Cloudflare's
free plan costs nothing. Anthropic usage is capped by `DAILY_COST_BUDGET_USD`.
