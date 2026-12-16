"""Admin console. Reached only by URL (/admin); not listed in the navigation."""
from __future__ import annotations

import datetime as dt

import streamlit as st

from core import auth, services
from core.client import client_ip, lock_keys
from core.config import get_settings
from core.registry import Project
from core.totp import new_secret, provisioning_uri, qr_png


def _fmt_ts(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if ts else "—"


def _login() -> None:
    settings = get_settings()
    st.markdown('<div class="pf-eyebrow">Restricted</div><h1>Admin sign-in</h1>', unsafe_allow_html=True)
    if not settings.admin_enabled:
        st.warning("The admin console is disabled because `ADMIN_TOTP_SECRET` isn't set. "
                   "Run `python -m scripts.enroll_totp` and set the printed secret as an environment variable.")
        return
    wait = services.lockout().seconds_remaining(*lock_keys())
    if wait:
        st.error(f"Too many attempts. Try again in {wait} seconds.")
        return
    with st.form("admin-login", clear_on_submit=True):
        code = st.text_input("6-digit code from Google Authenticator", max_chars=6, type="password")
        if st.form_submit_button("Sign in", type="primary"):
            ok, msg = auth.try_admin_login(code)
            if ok:
                st.rerun()
            st.error(msg)


def _access_codes_tab() -> None:
    settings = get_settings()
    store = services.access_codes()
    st.subheader("Create a recruiter access code")
    with st.form("new-code", clear_on_submit=True):
        c1, c2, c3 = st.columns([3, 1, 1])
        label = c1.text_input("Label", placeholder="e.g. Jane Doe – Acme recruiting")
        days = c2.number_input("Valid for (days)", 1, 365, settings.access_code_default_days)
        budget = c3.number_input("Token cap (0 = none)", 0, 5_000_000, 50_000, step=10_000)
        if st.form_submit_button("Generate code", type="primary"):
            plain, rec = store.create(label, int(days), int(budget))
            st.session_state["_new_code"] = (plain, rec.label, rec.expires_at)
    if new := st.session_state.pop("_new_code", None):
        plain, label, expires = new
        st.success(f"Code for **{label}**, valid until {_fmt_ts(expires)}. Copy it now: it won't be shown again.")
        st.code(plain, language=None)
        st.caption("Email it to the recruiter. They enter it on any project's “Try it yourself” section.")

    st.subheader("Existing codes")
    codes = store.all()
    if not codes:
        st.caption("No codes yet.")
    for rec in codes:
        status = "revoked" if rec.revoked else ("expired" if rec.expired else "active")
        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 3, 2])
            c1.markdown(f"**{rec.label}** · `…{rec.hint}` · {status}")
            c1.caption(f"Created {_fmt_ts(rec.created_at)} · expires {_fmt_ts(rec.expires_at)}")
            cap = f" / {rec.token_budget:,}" if rec.token_budget else ""
            c2.caption(f"Uses: {rec.uses} · last {_fmt_ts(rec.last_used_at)}")
            c2.caption(f"Tokens: {rec.tokens_used:,}{cap}")
            if not rec.revoked and c3.button("Revoke", key=f"rev-{rec.id}"):
                store.revoke(rec.id)
                st.rerun()
            if rec.revoked and c3.button("Delete", key=f"del-{rec.id}"):
                store.delete(rec.id)
                st.rerun()


def _usage_tab(projects: list[Project]) -> None:
    settings = get_settings()
    guard = services.usage()
    today = guard.today()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("LLM calls today", today.calls)
    c2.metric("Tokens today", f"{today.tokens:,}", help=f"Budget {settings.daily_token_budget:,}")
    c3.metric("Est. cost today", f"${today.cost_usd:.2f}", help=f"Budget ${settings.daily_cost_budget_usd:.2f}")
    c4.metric("Model", settings.anthropic_model if settings.llm_enabled else "not configured")
    if today.by_project:
        st.dataframe([{"project": k, "tokens": v} for k, v in today.by_project.items()], hide_index=True)
    st.caption("Counters are in memory and reset on restart and at midnight UTC.")

    st.subheader("Demo switches")
    guard.demos_enabled = st.toggle("All live demos enabled", value=guard.demos_enabled)
    for pr in projects:
        if not pr.uses_llm:
            continue
        on = st.toggle(pr.title, value=pr.slug not in guard.disabled_projects, key=f"tog-{pr.slug}")
        (guard.disabled_projects.discard if on else guard.disabled_projects.add)(pr.slug)


def _security_tab() -> None:
    lock = services.lockout()
    st.subheader("Blocked right now")
    blocked = lock.blocked()
    if not blocked:
        st.caption("Nobody is blocked.")
    for key, secs in blocked.items():
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"`{key}`, {secs}s left")
        if c2.button("Unblock", key=f"unb-{key}"):
            lock.unblock(key)
            st.rerun()
    st.caption(f"Your IP as the app sees it: `{client_ip()}`")

    st.subheader("Rotate the authenticator secret")
    st.caption("Generates a new secret and QR code. It takes effect only after you set it as "
               "`ADMIN_TOTP_SECRET` in Railway and redeploy, so the current code keeps working until then.")
    if st.button("Generate new secret"):
        st.session_state["_rot"] = new_secret()
    if secret := st.session_state.get("_rot"):
        s = get_settings()
        st.image(qr_png(provisioning_uri(secret, s.admin_account, s.admin_issuer)), width=220)
        st.code(secret, language=None)
        if st.button("Hide"):
            st.session_state.pop("_rot", None)
            st.rerun()


def render(projects: list[Project]) -> None:
    if not auth.is_admin():
        _login()
        return
    top = st.columns([5, 1])
    top[0].markdown('<div class="pf-eyebrow">Admin</div><h1 style="margin-top:.2rem">Console</h1>',
                    unsafe_allow_html=True)
    if top[1].button("Sign out"):
        auth.admin_logout()
        st.rerun()
    t1, t2, t3 = st.tabs(["Access codes", "Usage & demos", "Security"])
    with t1:
        _access_codes_tab()
    with t2:
        _usage_tab(projects)
    with t3:
        _security_tab()
