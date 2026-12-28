"""The shared template every project page follows: video → idea → metrics → hands-on demo."""
from __future__ import annotations

import re
from pathlib import Path

import streamlit as st

from core.context import make_context
from core.registry import PROJECTS_DIR, Project
from core.ui import esc, footer, status_badge


def _step(num: int, title: str) -> None:
    st.markdown(f'<div class="pf-step"><span class="pf-num">{num:02d}</span><h3>{esc(title)}</h3></div>',
                unsafe_allow_html=True)


def _placeholder(text: str) -> None:
    st.markdown(f'<div class="pf-placeholder">{esc(text)}</div>', unsafe_allow_html=True)


_YT = re.compile(r"^https://(www\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com)/")


def _render_metrics(metrics: dict) -> None:
    headline = metrics.get("headline", [])
    if headline:
        cols = st.columns(min(4, len(headline)))
        for i, m in enumerate(headline):
            cols[i % len(cols)].metric(m.get("label", ""), m.get("value", ""), m.get("delta"), help=m.get("help"))
    for table in metrics.get("tables", []):
        st.markdown(f"**{esc(table.get('title', ''))}**")
        st.dataframe(table.get("rows", []), hide_index=True, width="stretch")
    if notes := metrics.get("notes"):
        st.caption(notes)


SPECS_DIR = PROJECTS_DIR.parent / "specs"


def _spec_text(path: Path) -> str:
    """A spec as page Markdown: links to other files become plain text, and $ isn't read as maths."""
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"\[([^\]]+)\]\((?!https?:)[^)]*\)", r"\1", text)
    return re.sub(r"^#", "###", text.replace("$", "\\$"), flags=re.M)


def _render_how_built(project: Project) -> None:
    """AC-GUIDE-6.3: the spec, the change that built it, and the tests behind each item."""
    st.markdown("This project was built **spec first**. I approved what it should do before any code "
                "existed, and every requirement is tied to the automated tests that check it.")
    files = {"What it must do": SPECS_DIR / "business" / project.spec / "README.md",
             "The change that built it": SPECS_DIR / "changes" / f"{project.change}.md"}
    for label, path in files.items():
        if path.exists():
            with st.expander(label, icon=":material/description:"):
                st.markdown(_spec_text(path))
    if trace := project.trace():
        with st.expander("Which tests check each requirement", icon=":material/fact_check:"):
            st.dataframe([{"ID": k, "Requirement": v["text"], "Tests": len(v["tests"]),
                           "Test names": ", ".join(v["tests"])} for k, v in trace.items()],
                         hide_index=True, width="stretch")


def render(project: Project) -> None:
    tags = "".join(f'<span class="pf-badge">{esc(t)}</span>' for t in project.tags)
    st.markdown(
        f'<div class="pf-eyebrow">{esc(project.category)}</div>'
        f'<h1 style="margin:.3rem 0 .4rem">{esc(project.title)}</h1>'
        f'<p class="pf-muted" style="font-size:1.08rem;max-width:860px">{esc(project.tagline)}</p>'
        f"{status_badge(project.status)}{tags}",
        unsafe_allow_html=True,
    )
    if project.scenario:
        st.info(f"**Scenario:** {project.scenario}", icon=":material/description:")

    module = project.load_module()

    _step(1, "Watch the walkthrough")
    if project.youtube_url and _YT.match(project.youtube_url):
        st.video(project.youtube_url)
    else:
        _placeholder("The video walkthrough will be posted here when this project is finished.")

    _step(2, "The idea")
    idea = project.read_text("idea.md")
    if idea:
        st.markdown(idea)
    else:
        _placeholder("The write-up of the approach and design decisions is coming soon.")

    _step(3, "The numbers")
    metrics = project.metrics()
    if metrics:
        _render_metrics(metrics)
    else:
        _placeholder("Evaluation results will be published here.")

    _step(4, "Try it yourself")
    if module and hasattr(module, "render_demo") and project.status != "coming_soon":
        ctx = make_context(project)
        if not project.uses_llm or ctx.require_demo_access():
            module.render_demo(ctx)
    else:
        _placeholder("The hands-on demo isn't live yet. Check back soon.")

    if project.spec:
        _step(5, "How it was built")
        _render_how_built(project)

    if project.github_url:
        st.markdown(f"[View the code on GitHub ↗]({project.github_url})")
    footer()
