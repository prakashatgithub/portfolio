"""Admin sessions and recruiter demo access, both protected by the shared lockout."""
from __future__ import annotations

import time

import streamlit as st

from core import services
from core.client import lock_keys
from core.config import get_settings

_ADMIN_UNTIL = "_admin_until"
_DEMO_CODE_ID = "_demo_code_id"


# ---------------------------------------------------------------- admin ----
def is_admin() -> bool:
    return st.session_state.get(_ADMIN_UNTIL, 0) > time.time()


def admin_logout() -> None:
    st.session_state.pop(_ADMIN_UNTIL, None)


def try_admin_login(code: str) -> tuple[bool, str]:
    keys = lock_keys()
    lock = services.lockout()
    if (wait := lock.seconds_remaining(*keys)) > 0:
        return False, f"Too many attempts. Try again in {wait} seconds."
    if services.totp().verify(code):
        lock.register_success(*keys)
        st.session_state[_ADMIN_UNTIL] = time.time() + get_settings().admin_session_minutes * 60
        return True, "Signed in."
    left = lock.register_failure(*keys)
    if left == 0:
        return False, f"Too many attempts. Access is blocked for {get_settings().lockout_minutes} minutes."
    return False, f"That code didn't work. {left} attempt{'s' if left != 1 else ''} left."


# ----------------------------------------------------------------- demo ----
def demo_code_id() -> str | None:
    """The access-code id this session unlocked with, if it is still active."""
    code_id = st.session_state.get(_DEMO_CODE_ID)
    if not code_id:
        return None
    rec = services.access_codes().get(code_id)
    if rec is None or not rec.active:
        st.session_state.pop(_DEMO_CODE_ID, None)
        return None
    return code_id


def has_demo_access() -> bool:
    if get_settings().demo_gate == "open" or is_admin():
        return True
    return demo_code_id() is not None


def try_demo_unlock(code: str) -> tuple[bool, str]:
    keys = lock_keys()
    lock = services.lockout()
    if (wait := lock.seconds_remaining(*keys)) > 0:
        return False, f"Too many attempts. Try again in {wait} seconds."
    rec = services.access_codes().redeem(code)
    if rec:
        lock.register_success(*keys)
        st.session_state[_DEMO_CODE_ID] = rec.id
        return True, "Demos unlocked. Enjoy!"
    left = lock.register_failure(*keys)
    if left == 0:
        return False, f"Too many attempts. Access is blocked for {get_settings().lockout_minutes} minutes."
    return False, f"That code isn't valid. {left} attempt{'s' if left != 1 else ''} left."


def demo_gate(key: str = "demo") -> bool:
    """Render the access-code form if needed. Returns True when the visitor may run live demos."""
    if has_demo_access():
        return True
    st.markdown(
        '<div class="pf-gate"><div class="pf-gate-title">🔐 Live demo</div>'
        "<p>Live demos call paid models, so they're unlocked with an access code. "
        "If you're a recruiter or hiring manager and don't have one, reach out and I'll send you one.</p></div>",
        unsafe_allow_html=True,
    )
    with st.form(f"gate-{key}", clear_on_submit=True):
        code = st.text_input("Access code", max_chars=24, placeholder="16-character code", type="password")
        if st.form_submit_button("Unlock demos", type="primary"):
            ok, msg = try_demo_unlock(code)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
    return False
