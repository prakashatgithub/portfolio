"""Settings, loaded only from environment variables (never from committed files)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


def _int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    try:
        return float(raw) if raw else default
    except ValueError:
        return default


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # --- Admin auth -------------------------------------------------------
    admin_totp_secret: str = ""
    admin_issuer: str = "Prakash AI Portfolio"
    admin_account: str = "admin"
    admin_session_minutes: int = 30

    # --- Lockout ----------------------------------------------------------
    max_failed_attempts: int = 3
    lockout_minutes: int = 5

    # --- Demo gating & abuse limits ---------------------------------------
    demo_gate: str = "code"  # "code" (access code required) or "open"
    access_code_default_days: int = 14
    access_codes_file: Path = Path("data/access_codes.json")
    llm_calls_per_ip_per_hour: int = 30
    daily_token_budget: int = 300_000
    daily_cost_budget_usd: float = 3.0
    max_input_chars: int = 8_000
    max_source_chars: int = 40_000
    max_upload_mb: int = 5

    # --- LLM ----------------------------------------------------------------
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-opus-5-5"

    # --- Networking ---------------------------------------------------------
    trust_proxy_headers: bool = True

    # --- Public profile -----------------------------------------------------
    public_contact_email: str = ""
    show_sample_project: bool = False

    extra: dict = field(default_factory=dict)

    @property
    def admin_enabled(self) -> bool:
        return bool(self.admin_totp_secret)

    @property
    def llm_enabled(self) -> bool:
        return bool(self.anthropic_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        admin_totp_secret=os.getenv("ADMIN_TOTP_SECRET", "").strip().replace(" ", "").upper(),
        admin_issuer=os.getenv("ADMIN_TOTP_ISSUER", "Prakash AI Portfolio"),
        admin_account=os.getenv("ADMIN_TOTP_ACCOUNT", "admin"),
        admin_session_minutes=_int("ADMIN_SESSION_MINUTES", 30),
        max_failed_attempts=_int("MAX_FAILED_ATTEMPTS", 3),
        lockout_minutes=_int("LOCKOUT_MINUTES", 5),
        demo_gate=os.getenv("DEMO_GATE", "code").strip().lower() or "code",
        access_code_default_days=_int("ACCESS_CODE_DEFAULT_DAYS", 14),
        access_codes_file=Path(os.getenv("ACCESS_CODES_FILE", "data/access_codes.json")),
        llm_calls_per_ip_per_hour=_int("LLM_CALLS_PER_IP_PER_HOUR", 30),
        daily_token_budget=_int("DAILY_TOKEN_BUDGET", 300_000),
        daily_cost_budget_usd=_float("DAILY_COST_BUDGET_USD", 3.0),
        max_input_chars=_int("MAX_INPUT_CHARS", 8_000),
        max_source_chars=_int("MAX_SOURCE_CHARS", 40_000),
        max_upload_mb=_int("MAX_UPLOAD_MB", 5),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip(),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5").strip(),
        trust_proxy_headers=_bool("TRUST_PROXY_HEADERS", True),
        public_contact_email=os.getenv("PUBLIC_CONTACT_EMAIL", "").strip(),
        show_sample_project=_bool("SHOW_SAMPLE_PROJECT", False),
    )
