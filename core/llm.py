"""Guarded Anthropic client for project demos.

Every call goes through :func:`complete`, which enforces the kill switch, per-IP
rate limit, daily budget and the visitor's access-code budget, and then records
token usage and cost. :func:`send` is the unguarded request, used only by offline tools.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from core import services
from core.client import client_ip
from core.config import get_settings

log = logging.getLogger(__name__)


class DemoLimitError(RuntimeError):
    """Raised when a call is refused by a safeguard; the message is safe to show visitors."""


class ModelUnavailableError(DemoLimitError):
    """The model API failed; the message is safe to show visitors."""


@dataclass(frozen=True)
class CitedSpan:
    """One citation the API returned: which search result, and the exact text it refers to."""

    result_index: int
    cited_text: str


@dataclass(frozen=True)
class TextSegment:
    """A run of reply text and the citations that support it."""

    text: str
    citations: tuple[CitedSpan, ...] = ()


@dataclass
class LLMResult:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    stop_reason: str | None
    segments: list[TextSegment] = field(default_factory=list)


_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic

        _client = anthropic.Anthropic(api_key=get_settings().anthropic_api_key)
    return _client


def _count_chars(messages: list[dict]) -> tuple[int, int]:
    """Characters of (visitor and conversation text, source passages) in a request."""
    typed = sources = 0
    for message in messages:
        content = message.get("content", "")
        for block in content if isinstance(content, list) else [content]:
            if isinstance(block, dict) and block.get("type") == "search_result":
                sources += sum(len(part.get("text", "")) for part in block.get("content", []))
            else:
                typed += len(block.get("text", str(block)) if isinstance(block, dict) else str(block))
    return typed, sources


def _segments(content) -> list[TextSegment]:
    out = []
    for block in content:
        if getattr(block, "type", "") != "text":
            continue
        spans = tuple(CitedSpan(c.search_result_index, c.cited_text) for c in (getattr(block, "citations", None) or [])
                      if getattr(c, "type", "") == "search_result_location")
        out.append(TextSegment(block.text, spans))
    return out


def send(messages: list[dict], *, system: str | None = None, max_tokens: int = 2048, model: str | None = None,
         effort: str | None = None) -> LLMResult:
    """Make the request with no budget checks. ``cost_usd`` is an estimate."""
    import anthropic

    from core.usage import estimate_cost

    model = model or get_settings().anthropic_model
    kwargs: dict = dict(model=model, max_tokens=max_tokens, messages=messages)
    if system:
        kwargs["system"] = system
    if effort:
        kwargs["output_config"] = {"effort": effort}
    client = _get_client()
    try:
        if model in {"claude-opus-5-5", "claude-sonnet-5-5"}:
            # Server-side fallback: if the model declines, the API retries on a fallback model.
            resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                                               **kwargs)
        else:
            resp = client.messages.create(**kwargs)
    except anthropic.APIError as exc:
        log.warning("model call failed: %s", type(exc).__name__)
        raise ModelUnavailableError("The model isn't available right now. Please try again in a minute.") from exc

    in_tok, out_tok = resp.usage.input_tokens, resp.usage.output_tokens
    segments = _segments(resp.content)
    text = "".join(s.text for s in segments)
    if resp.stop_reason == "refusal":
        text, segments = "The model declined to answer this request.", []
    return LLMResult(text, resp.model, in_tok, out_tok, estimate_cost(resp.model, in_tok, out_tok),
                     resp.stop_reason, segments)


def complete(project: str, messages: list[dict], *, system: str | None = None, max_tokens: int = 2048,
             model: str | None = None, access_code_id: str | None = None, effort: str | None = None) -> LLMResult:
    settings = get_settings()
    if not settings.llm_enabled:
        raise DemoLimitError("Live model calls aren't configured on this deployment.")

    typed_chars, source_chars = _count_chars(messages)
    if source_chars > settings.max_source_chars:
        raise DemoLimitError("This request needs more source text than the demo allows.")
    if typed_chars > settings.max_input_chars:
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

    result = send(messages, system=system, max_tokens=max_tokens, model=model, effort=effort)
    result.cost_usd = guard.record(ip, project, result.model, result.input_tokens, result.output_tokens)
    if access_code_id:
        store.record_tokens(access_code_id, result.input_tokens + result.output_tokens)
    return result
