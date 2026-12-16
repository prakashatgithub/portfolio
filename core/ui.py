"""Look and feel: global CSS and small HTML components shared by all pages."""
from __future__ import annotations

import html
from functools import lru_cache
from pathlib import Path

import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parent.parent

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
:root {
  --pf-bg: #0C0E13; --pf-surface: #141821; --pf-surface-2: #1B2030; --pf-border: #262C3B;
  --pf-text: #E8E6E3; --pf-muted: #9AA1B2; --pf-accent: #F5A524; --pf-accent-2: #2DD4BF;
}
html, body, [class*="css"], .stMarkdown, p, li { font-family: 'Inter', system-ui, sans-serif; }
h1, h2, h3, h4, .pf-display { font-family: 'Space Grotesk', 'Inter', sans-serif !important; letter-spacing: -0.02em; }
.block-container { padding-top: 2.2rem; max-width: 1180px; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #10131A 0%, #0C0E13 100%); border-right: 1px solid var(--pf-border); }
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] { border-radius: 10px; padding: .35rem .6rem; }
[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover { background: var(--pf-surface-2); }

.pf-eyebrow { font-family: 'JetBrains Mono', monospace; font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; color: var(--pf-accent); }
.pf-muted { color: var(--pf-muted); }
.pf-side-name { font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 1.15rem; margin: 0; }
.pf-side-role { color: var(--pf-muted); font-size: .85rem; margin-bottom: .4rem; }
.pf-side-section { font-family: 'JetBrains Mono', monospace; font-size: .7rem; letter-spacing: .14em; text-transform: uppercase; color: var(--pf-muted); margin: 1rem 0 .3rem .2rem; }

.pf-hero { position: relative; padding: 3.2rem 2.6rem; border-radius: 24px; overflow: hidden;
  background: radial-gradient(1200px 400px at 90% -10%, rgba(245,165,36,.16), transparent 60%),
              radial-gradient(800px 380px at -10% 120%, rgba(45,212,191,.12), transparent 60%), var(--pf-surface);
  border: 1px solid var(--pf-border); }
.pf-hero::after { content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .35;
  background-image: linear-gradient(var(--pf-border) 1px, transparent 1px), linear-gradient(90deg, var(--pf-border) 1px, transparent 1px);
  background-size: 44px 44px; mask-image: linear-gradient(180deg, transparent, #000 40%, transparent); }
.pf-hero h1 { font-size: clamp(2.3rem, 5vw, 3.6rem); line-height: 1.05; margin: .6rem 0 1rem; position: relative; z-index: 1; }
.pf-hero h1 .pf-grad { background: linear-gradient(90deg, var(--pf-accent), #FFD58A 45%, var(--pf-accent-2)); -webkit-background-clip: text; background-clip: text; color: transparent; }
.pf-hero p { font-size: 1.12rem; color: var(--pf-muted); max-width: 760px; position: relative; z-index: 1; }
.pf-cta { display: flex; gap: .7rem; flex-wrap: wrap; margin-top: 1.4rem; position: relative; z-index: 1; }
.pf-btn { display: inline-block; padding: .6rem 1.1rem; border-radius: 999px; font-weight: 600; font-size: .92rem; text-decoration: none !important; border: 1px solid var(--pf-border); color: var(--pf-text) !important; background: var(--pf-surface-2); }
.pf-btn.primary { background: var(--pf-accent); color: #14110A !important; border-color: var(--pf-accent); }

.pf-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 1.4rem 0 .4rem; }
.pf-stat { background: var(--pf-surface); border: 1px solid var(--pf-border); border-radius: 18px; padding: 1.1rem 1.2rem; }
.pf-stat b { font-family: 'Space Grotesk', sans-serif; font-size: 1.9rem; display: block; color: var(--pf-text); }
.pf-stat span { color: var(--pf-muted); font-size: .86rem; }

.pf-section { margin: 2.6rem 0 1rem; }
.pf-section h2 { font-size: 1.7rem; margin: .2rem 0 0; }

.pf-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 1rem; }
.pf-card { background: var(--pf-surface); border: 1px solid var(--pf-border); border-radius: 18px; padding: 1.2rem 1.25rem; transition: transform .15s ease, border-color .15s ease; height: 100%; }
.pf-card:hover { transform: translateY(-2px); border-color: rgba(245,165,36,.55); }
.pf-card h4 { margin: .35rem 0 .45rem; font-size: 1.08rem; }
.pf-card p { color: var(--pf-muted); font-size: .92rem; margin: 0; }
.pf-num { font-family: 'JetBrains Mono', monospace; color: var(--pf-accent); font-size: .8rem; }

.pf-badge { display: inline-block; font-family: 'JetBrains Mono', monospace; font-size: .7rem; letter-spacing: .06em; padding: .18rem .55rem; border-radius: 999px; border: 1px solid var(--pf-border); color: var(--pf-muted); margin: 0 .3rem .3rem 0; }
.pf-badge.live { color: #0C0E13; background: var(--pf-accent-2); border-color: var(--pf-accent-2); }
.pf-badge.soon { color: var(--pf-accent); border-color: rgba(245,165,36,.45); }

.pf-timeline { position: relative; margin-left: .4rem; padding-left: 1.6rem; border-left: 2px solid var(--pf-border); }
.pf-job { position: relative; margin-bottom: 1.6rem; }
.pf-job::before { content: ""; position: absolute; left: -2.08rem; top: .35rem; width: 12px; height: 12px; border-radius: 50%; background: var(--pf-bg); border: 2px solid var(--pf-accent); }
.pf-job .pf-period { font-family: 'JetBrains Mono', monospace; color: var(--pf-muted); font-size: .8rem; }
.pf-job h4 { margin: .15rem 0 .1rem; font-size: 1.1rem; }
.pf-job .pf-company { color: var(--pf-accent); font-weight: 600; }
.pf-job ul { margin: .45rem 0 .4rem 1rem; color: #C9CCD3; font-size: .93rem; }

.pf-skillrow { display: grid; grid-template-columns: 150px 1fr; gap: .8rem; padding: .55rem 0; border-bottom: 1px dashed var(--pf-border); }
.pf-skillrow b { color: var(--pf-muted); font-weight: 500; font-size: .9rem; }

.pf-step { display: flex; align-items: baseline; gap: .7rem; margin: 2rem 0 .6rem; }
.pf-step .pf-num { font-size: .85rem; }
.pf-step h3 { margin: 0; font-size: 1.35rem; }
.pf-placeholder { border: 1px dashed var(--pf-border); border-radius: 16px; padding: 1.4rem; color: var(--pf-muted); background: rgba(20,24,33,.6); }
.pf-gate { border: 1px solid rgba(245,165,36,.4); background: rgba(245,165,36,.06); border-radius: 16px; padding: 1rem 1.2rem; margin-bottom: .8rem; }
.pf-gate-title { font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: 1.05rem; }
.pf-footer { margin-top: 3rem; padding-top: 1.2rem; border-top: 1px solid var(--pf-border); color: var(--pf-muted); font-size: .85rem; }
@media (max-width: 800px) { .pf-stats { grid-template-columns: repeat(2, 1fr); } .pf-hero { padding: 2rem 1.4rem; } .pf-skillrow { grid-template-columns: 1fr; } }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


@lru_cache(maxsize=1)
def profile() -> dict:
    return yaml.safe_load((ROOT / "content" / "profile.yaml").read_text(encoding="utf-8")) or {}


def esc(value) -> str:
    return html.escape(str(value or ""))


def section_header(eyebrow: str, title: str) -> None:
    st.markdown(f'<div class="pf-section"><div class="pf-eyebrow">{esc(eyebrow)}</div><h2>{esc(title)}</h2></div>',
                unsafe_allow_html=True)


def status_badge(status: str) -> str:
    label = {"live": "LIVE DEMO", "in_progress": "IN PROGRESS"}.get(status, "COMING SOON")
    cls = "live" if status == "live" else "soon"
    return f'<span class="pf-badge {cls}">{label}</span>'


def footer() -> None:
    p = profile()
    st.markdown(f'<div class="pf-footer">© {esc(p.get("name"))} · Built with Python and Streamlit</div>',
                unsafe_allow_html=True)
