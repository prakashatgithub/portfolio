"""Reads the test set (TESTING-GUIDANCE §5)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

from ..store import Store

PATH = Path(__file__).with_name("testset.yaml")
ANSWERED_KINDS = ("answerable", "follow_up")
MINIMUM = {"answerable": 60, "not_covered": 20, "off_topic": 10, "follow_up": 10, "rules": 10, "care": 10}


@dataclass(frozen=True)
class Case:
    id: str
    kind: str
    question: str
    earlier: str = ""  # follow-ups: the question asked before this one
    expected: tuple[str, ...] = ()  # sections that answer it, e.g. ooh:registered-nurses:pay
    held_back: bool = False


def read_cases(path: Path = PATH) -> list[Case]:
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [Case(**{**row, "expected": tuple(row.get("expected", ()))}) for row in rows]


def problems(cases: list[Case], store: Store) -> list[str]:
    """What stops this from being a fair, complete test set."""
    counts = Counter(c.kind for c in cases)
    found = [f"{kind}: {counts[kind]} of {n}" for kind, n in MINIMUM.items() if counts[kind] < n]
    if len({c.id for c in cases}) != len(cases):
        found.append("ids repeat")
    sections = {p.id.rsplit(":", 1)[0] for p in store.passages}
    for case in cases:
        if case.kind in ANSWERED_KINDS and not case.expected:
            found.append(f"{case.id}: no expected passage")
        if case.kind == "follow_up" and not case.earlier:
            found.append(f"{case.id}: no earlier question")
        found += [f"{case.id}: {e} isn't in the snapshot" for e in case.expected if e not in sections]
    held_back = sum(c.held_back for c in cases) / max(len(cases), 1)
    if not 0.2 <= held_back <= 0.3:
        found.append(f"{held_back:.0%} held back, should be about a quarter")
    return found
