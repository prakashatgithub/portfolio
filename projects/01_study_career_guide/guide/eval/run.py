"""Measure the guide on its test set.

python -m projects.01_study_career_guide.guide.eval.run --search-only   # free
python -m projects.01_study_career_guide.guide.eval.run                 # prints a cost estimate and stops
python -m projects.01_study_career_guide.guide.eval.run --yes           # calls the paid model
python -m projects.01_study_career_guide.guide.eval.run --report        # rebuild metrics.json from results.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, get_args

import yaml

from core import llm
from core.config import get_settings

from .. import answer
from ..embedding import Embedder
from ..models import Answer, Turn
from ..search import Method, PassageSearch
from ..store import Store
from .report import build_metrics
from .testset import ANSWERED_KINDS, Case, problems, read_cases

PROJECT = Path(__file__).resolve().parents[2]
RESULTS, NOTES = Path(__file__).with_name("results.json"), Path(__file__).with_name("failure_notes.yaml")
WORKERS = 4
JUDGE = """You check whether statements are supported by their sources. For each numbered statement, reply on its own \
line with the number and yes or no, such as "1: yes".
- Statement with sources: yes only if the sources state everything it says, including who, how much and when.
- Statement with no source: yes only if it makes no factual claim, such as a lead-in to a list.
Reply with nothing else."""


def found(case: Case, search: PassageSearch, subject: str, method: Method = "combined") -> bool:
    ids = {p.id.rsplit(":", 1)[0] for p in search.find(case.question, subject=subject, method=method)}
    return bool(ids & set(case.expected))


def expected_subject(case: Case, store: Store) -> str:
    """What the earlier question was about, for measuring search without calling the model."""
    if case.kind != "follow_up":
        return ""
    subject = case.expected[0].split(":")[1]
    return store.careers[subject].title if subject in store.careers else store.majors[subject].title


def search_quality(cases: list[Case], store: Store, search: PassageSearch) -> dict[str, float]:
    asked = [c for c in cases if c.kind in ANSWERED_KINDS]
    return {
        m: sum(found(c, search, expected_subject(c, store), m) for c in asked) / len(asked) for m in get_args(Method)
    }


def judge(reply: Answer) -> tuple[list[dict[str, Any]], float]:
    parts = []
    for n, s in enumerate(reply.statements, 1):
        sources = "\n".join(f"  Source: {c.passage.subject_title}. {c.passage.text}" for c in s.citations)
        parts.append(f"{n}. {s.text}\n{sources or '  No source.'}")
    result = llm.send([{"role": "user", "content": "\n\n".join(parts)}], system=JUDGE, max_tokens=4000, effort="low")
    verdicts = {
        int(n): v.lower() == "yes" for n, v in re.findall(r"^\s*(\d+)\s*:\s*(yes|no)\b", result.text, re.M | re.I)
    }
    if set(verdicts) != set(range(1, len(reply.statements) + 1)):
        raise RuntimeError("The judge didn't rate every statement.")
    return [{"statement": s.text, "supported": verdicts[n]} for n, s in enumerate(reply.statements, 1)], result.cost_usd


def run_case(case: Case, store: Store, search: PassageSearch) -> dict[str, Any]:
    spent: list[float] = []

    def complete(messages, **kwargs):
        result = llm.send(messages, **kwargs)
        spent.append(result.cost_usd)
        return result

    history = []
    if case.earlier:
        first = answer.ask(case.earlier, store=store, search=search, complete=complete)
        if isinstance(first, Answer):
            history = [Turn(case.earlier, first)]
        spent.clear()
    started = time.perf_counter()
    reply = answer.ask(case.question, store=store, search=search, complete=complete, history=history)
    seconds = time.perf_counter() - started
    judgements = judge(reply)[0] if isinstance(reply, Answer) else []
    subject = history[-1].answer.subject_title if history else ""
    return {
        "id": case.id,
        "kind": case.kind,
        "held_back": case.held_back,
        "question": case.question,
        "outcome": "answered" if isinstance(reply, Answer) else reply.reason.value if reply else "error",
        "text": reply.text if isinstance(reply, Answer) else "",
        "removed": reply.removed if isinstance(reply, Answer) else 0,
        "found": found(case, search, subject) if case.expected else None,
        "judgements": judgements,
        "seconds": round(seconds, 2),
        "cost_usd": round(sum(spent), 5),
    }


def write_report(cases: list[Case]) -> None:
    run = json.loads(RESULTS.read_text(encoding="utf-8"))
    notes = yaml.safe_load(NOTES.read_text(encoding="utf-8")) if NOTES.exists() else {}
    metrics = build_metrics(run, cases, notes or {})
    (PROJECT / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Wrote metrics.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--search-only", action="store_true")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    cases = read_cases()
    if args.report:
        write_report(cases)
        return 0
    store = Store(PROJECT / "data" / "guide.sqlite")
    if found_problems := problems(cases, store):
        print("The test set has problems:\n  " + "\n  ".join(found_problems), file=sys.stderr)
        return 1
    search = PassageSearch(store, Embedder())
    quality = search_quality(cases, store, search)
    print("Right passage in the top 8: " + ", ".join(f"{m} {q:.0%}" for m, q in quality.items()))
    if args.search_only:
        return 0
    calls = len(cases) * 2 + sum(bool(c.earlier) for c in cases)
    print(f"This makes up to {calls} model calls with {get_settings().anthropic_model}, about ${calls * 0.03:.2f}.")
    if not args.yes:
        print("Run again with --yes to go ahead.")
        return 0
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda c: run_case(c, store, search), cases))
    run = {
        "date": dt.date.today().isoformat(),
        "model": get_settings().anthropic_model,
        "snapshot": store.date,
        "search": quality,
        "results": results,
    }
    RESULTS.write_text(json.dumps(run, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote results.json. Spent about ${sum(r['cost_usd'] for r in results):.2f} on answers, plus judging.")
    write_report(cases)
    return 0


if __name__ == "__main__":
    sys.exit(main())
