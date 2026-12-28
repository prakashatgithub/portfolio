"""Landing page: hero, stats, project overview, experience, skills."""
from __future__ import annotations

import datetime as dt

import streamlit as st

from core.config import get_settings
from core.registry import Project
from core.ui import esc, footer, profile, section_header, status_badge


def _years_since(yyyy_mm: str) -> int:
    try:
        y, m = (int(x) for x in str(yyyy_mm).split("-"))
    except ValueError:
        return 0
    today = dt.date.today()
    return today.year - y - (1 if today.month < m else 0)


def render(projects: list[Project], pages: dict) -> None:
    p = profile()
    links = p.get("links", {}) or {}
    email = get_settings().public_contact_email

    first, *rest = (p.get("name") or "").split(" ", 1)
    ctas = ['<a class="pf-btn primary" href="#projects" target="_self">See the projects</a>']
    if links.get("linkedin"):
        ctas.append(f'<a class="pf-btn" href="{esc(links["linkedin"])}" target="_blank">LinkedIn</a>')
    if links.get("github"):
        ctas.append(f'<a class="pf-btn" href="{esc(links["github"])}" target="_blank">GitHub</a>')
    if links.get("resume_pdf"):
        ctas.append(f'<a class="pf-btn" href="{esc(links["resume_pdf"])}" target="_blank">Résumé (PDF)</a>')
    if email:
        ctas.append(f'<a class="pf-btn" href="mailto:{esc(email)}">Email me</a>')

    st.markdown(
        f"""
<div class="pf-hero">
  <div class="pf-eyebrow">{esc(p.get("role"))} · {esc(p.get("location"))}</div>
  <h1>Hi, I'm {esc(first)}.<br><span class="pf-grad">{esc(p.get("hero_tagline", ""))}</span></h1>
  <p>{esc(p.get("headline"))}</p>
  <div class="pf-cta">{''.join(ctas)}</div>
</div>""",
        unsafe_allow_html=True,
    )

    live = sum(1 for pr in projects if pr.is_live)
    stats = [
        (f"{_years_since(p.get('career_start', '2006-07'))}+", "years shipping production software"),
        (str(len(p.get("experience", []))), "companies, from healthcare to fintech"),
        (str(len(projects)), "AI projects, from RAG to deep learning"),
        (str(live), "live demos you can try"),
    ]
    st.markdown('<div class="pf-stats">' + "".join(
        f'<div class="pf-stat"><b>{esc(v)}</b><span>{esc(label)}</span></div>' for v, label in stats) + "</div>",
        unsafe_allow_html=True)

    section_header("About", "What this portfolio is")
    st.markdown(f'<p class="pf-muted" style="font-size:1.05rem;max-width:880px">{esc(p.get("summary"))}</p>',
                unsafe_allow_html=True)
    focus = p.get("focus_areas", [])
    if focus:
        st.markdown('<div class="pf-grid">' + "".join(
            f'<div class="pf-card"><h4>{esc(f["title"])}</h4><p>{esc(f["text"])}</p></div>' for f in focus)
            + "</div>", unsafe_allow_html=True)

    st.markdown('<a id="projects"></a>', unsafe_allow_html=True)
    section_header("Projects", "Seven AI projects in education, healthcare and travel")
    cols = st.columns(3)
    for i, pr in enumerate(projects):
        with cols[i % 3]:
            with st.container(border=True):
                st.markdown(
                    f'<div class="pf-num">{i + 1:02d} · {esc(pr.category or "Project")}</div>'
                    f'<h4 style="margin:.3rem 0 .4rem">{esc(pr.title)}</h4>'
                    f'<p class="pf-muted" style="font-size:.9rem;min-height:4.2em">{esc(pr.tagline)}</p>'
                    f"{status_badge(pr.status)}",
                    unsafe_allow_html=True,
                )
                st.page_link(pages[pr.slug], label="Open project", icon=":material/arrow_forward:")

    section_header("Experience", "Where I've worked")
    jobs = []
    for job in p.get("experience", []):
        bullets = "".join(f"<li>{esc(h)}</li>" for h in job.get("highlights", []))
        stack = "".join(f'<span class="pf-badge">{esc(t)}</span>' for t in job.get("stack", []))
        jobs.append(
            f'<div class="pf-job"><div class="pf-period">{esc(job.get("period"))}</div>'
            f'<h4>{esc(job.get("title"))} · <span class="pf-company">{esc(job.get("company"))}</span></h4>'
            f"<ul>{bullets}</ul><div>{stack}</div></div>")
    st.markdown('<div class="pf-timeline">' + "".join(jobs) + "</div>", unsafe_allow_html=True)

    section_header("Toolbox", "Skills")
    rows = "".join(
        f'<div class="pf-skillrow"><b>{esc(group)}</b><div>'
        + "".join(f'<span class="pf-badge">{esc(s)}</span>' for s in items) + "</div></div>"
        for group, items in (p.get("skills") or {}).items())
    st.markdown(rows, unsafe_allow_html=True)

    edu = p.get("education", [])
    if edu:
        section_header("Education", "Background")
        for e in edu:
            st.markdown(f'**{esc(e.get("degree"))}**, {esc(e.get("school"))} · <span class="pf-muted">{esc(e.get("year"))}</span>',
                        unsafe_allow_html=True)
    footer()
