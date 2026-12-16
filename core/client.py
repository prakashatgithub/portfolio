"""Who is this visitor? Client IP (proxy-aware) and a per-browser-session id."""
from __future__ import annotations

import ipaddress
import uuid

import streamlit as st

from core.config import get_settings


def _valid_ip(value: str) -> str | None:
    value = (value or "").strip()
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def resolve_ip(headers: dict, socket_ip: str | None, trust_proxy: bool) -> str:
    """Prefer Cloudflare's header, then the left-most X-Forwarded-For entry, then the socket."""
    if trust_proxy:
        lower = {k.lower(): v for k, v in (headers or {}).items()}
        for name in ("cf-connecting-ip", "x-real-ip"):
            if ip := _valid_ip(lower.get(name, "")):
                return ip
        xff = lower.get("x-forwarded-for", "")
        if xff and (ip := _valid_ip(xff.split(",")[0])):
            return ip
    return _valid_ip(socket_ip or "") or "unknown"


def client_ip() -> str:
    try:
        headers = dict(st.context.headers)
    except Exception:
        headers = {}
    socket_ip = getattr(st.context, "ip_address", None)
    return resolve_ip(headers, socket_ip, get_settings().trust_proxy_headers)


def session_id() -> str:
    if "_sid" not in st.session_state:
        st.session_state["_sid"] = uuid.uuid4().hex
    return st.session_state["_sid"]


def lock_keys() -> tuple[str, str]:
    """Keys used for lockout: the IP and this browser session."""
    return f"ip:{client_ip()}", f"session:{session_id()}"
