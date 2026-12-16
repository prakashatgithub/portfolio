"""Portfolio shell. Run with:  streamlit run app.py"""
from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="Prakash Sathiyamoorthy · AI Portfolio", page_icon="✦", layout="wide",
                   initial_sidebar_state="expanded")

from core import auth, services  # noqa: E402
from core.client import lock_keys  # noqa: E402
from core.config import get_settings  # noqa: E402
from core.registry import discover  # noqa: E402
from core.ui import esc, inject_css, profile  # noqa: E402
from views import admin, home, project  # noqa: E402

inject_css()

# Safeguard 1: anyone who failed 3 codes in a row is blocked from the whole site for a while.
wait = services.lockout().seconds_remaining(*lock_keys())
if wait:
    st.error(f"Access from your network is temporarily blocked after too many failed codes. "
             f"Try again in {wait // 60}m {wait % 60}s.")
    st.stop()

settings = get_settings()
projects = discover(include_template=settings.show_sample_project)


def _project_page(p):
    def _run():
        project.render(p)
    return st.Page(_run, title=p.title, icon=p.icon, url_path=p.slug)


home_page = st.Page(lambda: home.render(projects, project_pages), title="Home", icon=":material/home:",
                    url_path="home", default=True)
project_pages = {p.slug: _project_page(p) for p in projects}
admin_page = st.Page(lambda: admin.render(projects), title="Admin", icon=":material/admin_panel_settings:",
                     url_path="admin")

current = st.navigation([home_page, *project_pages.values(), admin_page], position="hidden")

with st.sidebar:
    prof = profile()
    st.markdown(f'<p class="pf-side-name">{esc(prof.get("name"))}</p>'
                f'<div class="pf-side-role">{esc(prof.get("role"))} · AI portfolio</div>', unsafe_allow_html=True)
    st.page_link(home_page, label="Home & experience", icon=":material/home:")
    st.markdown('<div class="pf-side-section">ClaimPilot projects</div>', unsafe_allow_html=True)
    for i, p in enumerate(projects, 1):
        st.page_link(project_pages[p.slug], label=f"{i:02d}  {p.title}", icon=p.icon)
    if auth.is_admin():
        st.markdown('<div class="pf-side-section">Admin</div>', unsafe_allow_html=True)
        st.page_link(admin_page, label="Console", icon=":material/admin_panel_settings:")
    elif auth.has_demo_access() and settings.demo_gate != "open":
        st.caption("✓ Live demos unlocked")

current.run()
