"""Process-wide singletons shared by every visitor session."""
from __future__ import annotations

import streamlit as st

from core.access_codes import AccessCodeStore
from core.config import get_settings
from core.lockout import LockoutManager
from core.totp import TotpVerifier
from core.usage import UsageGuard


@st.cache_resource
def lockout() -> LockoutManager:
    s = get_settings()
    return LockoutManager(max_failures=s.max_failed_attempts, lockout_seconds=s.lockout_minutes * 60)


@st.cache_resource
def totp() -> TotpVerifier:
    return TotpVerifier(get_settings().admin_totp_secret)


@st.cache_resource
def access_codes() -> AccessCodeStore:
    return AccessCodeStore(get_settings().access_codes_file)


@st.cache_resource
def usage() -> UsageGuard:
    s = get_settings()
    return UsageGuard(s.llm_calls_per_ip_per_hour, s.daily_token_budget, s.daily_cost_budget_usd)
