"""Guarded Anthropic client for project demos.

Every call goes through :func:`complete`, which enforces the kill switch, per-IP
rate limit, daily budget and the visitor's access-code budget, and then records
token usage and cost.
"""
from __future__ import annotations

from dataclasses import dataclass

from core import services
from core.client import client_ip
from core.config import get_settings


class DemoLimitError(RuntimeError):
    """Raised when a call is refused by a safeguard; the message is safe to show visitors."""


@dataclass
class LLMResult:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    stop_reason: str | None


_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic

        _client = anthropic.Anthropic(api_key=get_settings().anthropic_api_key)
    return _client


def complete(project: str, messages: list[dict], *, system: str | None = None, max_tokens: int = 2048,
             model: str | None = None, access_code_id: str | None = None) -> LLMResult:
    settings = get_settings()
    if not settings.llm_enabled:
        raise DemoLimitError("Live model calls aren't configured on this deployment.")

    total_chars = sum(len(str(m.get("content", ""))) for m in messages)
    if total_chars > settings.max_input_chars:
        raise DemoLimitError(f"Input is too long (limit {settings.max_input_chars:,} characters).")

    ip = client_ip()
    guard = services.usage()
    if reason := guard.check(ip, project):
        raise DemoLimitError(reason)

    store = services.access_codes()
    if access_code_id:
        rec = store.get(access_code_id)
        if rec is None or not rec.active:
            raise DemoLimitError("Your access code is no longer valid.")
        if rec.budget_left == 0:
            raise DemoLimitError("Your access code has used its token allowance.")

    model = model or settings.anthropic_model
    kwargs = dict(model=model, max_tokens=max_tokens, messages=messages)
    if system:
        kwargs["system"] = system
    client = _get_client()
    if model in {"claude-opus-5-5", "claude-sonnet-5-5"}:
        # Server-side fallback: if the model declines, the API retries on a fallback model.
        resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
    else:
        resp = client.messages.create(**kwargs)

    in_tok, out_tok = resp.usage.input_tokens, resp.usage.output_tokens
    cost = guard.record(ip, project, resp.model, in_tok, out_tok)
    if access_code_id:
        store.record_tokens(access_code_id, in_tok + out_tok)

    if resp.stop_reason == "refusal":
        text = "The model declined to answer this request."
    else:
        text = "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text")
    return LLMResult(text, resp.model, in_tok, out_tok, cost, resp.stop_reason)
