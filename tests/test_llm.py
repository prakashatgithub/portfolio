"""The guarded model client: what is counted, what is returned, and what a failure looks like."""

from types import SimpleNamespace as NS

import anthropic
import pytest

from core import llm
from core.config import Settings
from core.usage import UsageGuard


@pytest.fixture
def api(monkeypatch):
    calls = []
    citation = NS(type="search_result_location", search_result_index=0, cited_text="Source text.")
    reply = NS(
        usage=NS(input_tokens=1000, output_tokens=100),
        model="claude-opus-5-5",
        stop_reason="end_turn",
        content=[
            NS(type="thinking"),
            NS(type="text", text="Plain ", citations=None),
            NS(type="text", text="cited.", citations=[citation]),
        ],
    )

    def create(**kwargs):
        calls.append(kwargs)
        if isinstance(reply, Exception):
            raise reply
        return reply

    messages = NS(create=create)
    guard = UsageGuard(5, 10_000, 1.0)
    monkeypatch.setattr(llm, "_client", NS(messages=messages, beta=NS(messages=messages)))
    monkeypatch.setattr(
        llm, "get_settings", lambda: Settings(anthropic_api_key="x", max_input_chars=10, max_source_chars=100)
    )
    monkeypatch.setattr(llm, "client_ip", lambda: "1.1.1.1")
    monkeypatch.setattr(llm.services, "usage", lambda: guard)
    monkeypatch.setattr(llm.services, "access_codes", lambda: None)
    return NS(calls=calls, reply=reply, guard=guard)


def user(typed, source=""):
    result = {"type": "search_result", "content": [{"type": "text", "text": source}]}
    return [{"role": "user", "content": [result, {"type": "text", "text": typed}]}]


def test_returns_citations_and_records_usage(api):
    result = llm.complete("p", user("hi", "s" * 100), effort="low")
    assert result.text == "Plain cited."
    assert result.segments == [
        llm.TextSegment("Plain "),
        llm.TextSegment("cited.", (llm.CitedSpan(0, "Source text."),)),
    ]
    assert api.calls[0]["output_config"] == {"effort": "low"}
    assert api.guard.today().tokens == 1100
    assert result.cost_usd == pytest.approx(0.006)


@pytest.mark.parametrize("messages", [user("x" * 11), [{"role": "user", "content": "x" * 11}], user("hi", "s" * 101)])
def test_visitor_text_and_sources_have_separate_limits(api, messages):
    with pytest.raises(llm.DemoLimitError):
        llm.complete("p", messages)
    assert not api.calls


def test_api_failure_is_a_friendly_error(api, monkeypatch):
    def fail(**_):
        raise anthropic.APIConnectionError(request=None)

    monkeypatch.setattr(llm._client.messages, "create", fail)
    with pytest.raises(llm.ModelUnavailableError, match="isn't available"):
        llm.complete("p", user("hi"))
    assert api.guard.today().calls == 0


def test_refusal_has_no_segments(api):
    api.reply.stop_reason = "refusal"
    result = llm.complete("p", user("hi"))
    assert result.segments == [] and "declined" in result.text
