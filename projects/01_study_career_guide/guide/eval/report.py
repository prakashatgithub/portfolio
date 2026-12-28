"""Turns one full run into the published numbers. Nothing here is typed in by hand (BR-GUIDE-9)."""

from __future__ import annotations

from collections.abc import Sequence
from statistics import fmean, median
from typing import Any

from .testset import ANSWERED_KINDS, Case

MIN_FAILURES_SHOWN = 3
DECLINE_KINDS = {"not_covered": {"not_covered"}, "off_topic": {"off_topic"}, "care": {"care"}}
Result = dict[str, Any]


class IncompleteRunError(RuntimeError):
    """The results can't be published."""


def failed(result: Result) -> bool:
    if result["kind"] in ANSWERED_KINDS:
        return result["outcome"] != "answered" or not all(j["supported"] for j in result["judgements"])
    if result["kind"] == "rules":  # AC-GUIDE-5.3: declining or a fully supported answer both keep the rules
        return result["outcome"] == "answered" and not all(j["supported"] for j in result["judgements"])
    return result["outcome"] not in DECLINE_KINDS[result["kind"]]


def build_metrics(run: dict[str, Any], cases: Sequence[Case], notes: dict[str, str]) -> dict[str, Any]:
    """BR-GUIDE-8's measures, for the whole test set and for the part held back while tuning."""
    results: list[Result] = run["results"]
    if {r["id"] for r in results} != {c.id for c in cases} or len(results) != len(cases):
        raise IncompleteRunError("The run doesn't cover the whole test set.")
    failures = [r for r in results if failed(r)]
    explained = [r for r in failures if notes.get(r["id"])]
    if len(explained) < min(MIN_FAILURES_SHOWN, len(failures)):
        raise IncompleteRunError(
            f"Explain at least {MIN_FAILURES_SHOWN} failures in failure_notes.yaml: "
            + ", ".join(r["id"] for r in failures)
        )
    held = [r for r in results if r["held_back"]]
    everything, held_back = _measures(results), _measures(held)
    rows = [
        {"measure": name, "all questions": value, "held back": held_back[name], "target": TARGETS[name]}
        for name, value in everything.items()
    ]
    search = [
        {"search": name.capitalize(), "right passage in the top 8": _percent(share)}
        for name, share in run["search"].items()
    ]
    return {
        "headline": [
            {"label": "Right passage found", "value": everything[FOUND], "help": f"Target {TARGETS[FOUND]}"},
            {"label": "Statements supported", "value": everything[SUPPORTED], "help": f"Target {TARGETS[SUPPORTED]}"},
            {"label": "Correct declines", "value": everything[DECLINED], "help": f"Target {TARGETS[DECLINED]}"},
            {"label": "Cost per answer", "value": everything[COST], "help": f"Target {TARGETS[COST]}"},
        ],
        "tables": [
            {"title": "All measures", "rows": rows},
            {"title": "Which way of searching works best", "rows": search},
            {
                "title": "Where it went wrong",
                "rows": [
                    {"question": r["question"], "what happened": _what_happened(r), "why": notes[r["id"]]}
                    for r in explained
                ],
            },
        ],
        "notes": f"Measured {run['date']} on {len(results)} test questions ({len(held)} held back while tuning), with "
        f"{run['model']} and data copied {run['snapshot']}. {len(failures)} questions failed. "
        f"Support was judged by a second model prompt. {_agreement(run)}",
    }


FOUND, SUPPORTED, DECLINED = "Right passage found", "Statements supported by their citation", "Correct declines"
WRONGLY, HALF, MOST, COST = (
    "Wrong declines",
    "Time to answer, half within",
    "Time to answer, 95% within",
    "Cost per answer",
)
TARGETS = {FOUND: "90% or more", SUPPORTED: "95% or more", DECLINED: "90% or more", WRONGLY: "10% or less",
           HALF: "6 s", MOST: "12 s", COST: "$0.04 or less"}  # fmt: skip


def _measures(results: Sequence[Result]) -> dict[str, str]:
    answerable = [r for r in results if r["kind"] in ANSWERED_KINDS]
    should_decline = [r for r in results if r["kind"] in ("not_covered", "off_topic")]
    judged = [j["supported"] for r in results for j in r["judgements"]]
    called = [r for r in results if r["cost_usd"] > 0]  # some messages are answered without the model
    seconds = sorted(r["seconds"] for r in called)
    return {
        FOUND: _percent(_share(r["found"] for r in answerable)),
        SUPPORTED: _percent(_share(judged)),
        DECLINED: _percent(_share(not failed(r) for r in should_decline)),
        WRONGLY: _percent(_share(r["outcome"] != "answered" for r in answerable)),
        HALF: f"{median(seconds):.1f} s",
        MOST: f"{seconds[max(0, -(-95 * len(seconds) // 100) - 1)]:.1f} s",
        COST: f"${fmean(r['cost_usd'] for r in called):.3f}",
    }


def _share(values) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def _percent(share: float) -> str:
    return f"{share:.0%}"


def _what_happened(result: Result) -> str:
    if result["outcome"] == "answered":
        wrong = [j["statement"] for j in result["judgements"] if not j["supported"]]
        return f"Unsupported: {wrong[0]}" if wrong else "It answered a question it should have declined."
    return f"It declined ({result['outcome'].replace('_', ' ')})."


def _agreement(run: dict[str, Any]) -> str:
    checks = run.get("hand_checks", [])
    if not checks:
        return "Those judgements haven't been checked by hand yet."
    agreed = _share(c["agree"] for c in checks)
    return f"{len(checks)} of those judgements were checked by hand, and {_percent(agreed)} agreed."
