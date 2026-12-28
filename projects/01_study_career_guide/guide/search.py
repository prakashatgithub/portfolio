"""Finds the passages most likely to answer a question (ADR-0003)."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Literal

import numpy as np

from .models import Passage
from .store import Store

PASSAGES_PER_ANSWER = 8
_CANDIDATES = 40
_RRF_K = 60
_STOPWORDS = frozenset(
    "a an and are as at be can could did do does for from get have how i if in is it its like me my "
    "need of on or should so that the their them they this to want was what when where which who "
    "will with would you your much many".split()
)

Embed = Callable[[str], np.ndarray]
Method = Literal["keyword", "meaning", "combined"]


class PassageSearch:
    def __init__(self, store: Store, embed: Embed):
        self._store = store
        self._embed = embed

    def find(
        self, question: str, subject: str = "", method: Method = "combined", limit: int = PASSAGES_PER_ANSWER
    ) -> list[Passage]:
        """Best passages first. ``subject`` is what a follow-up question refers to (AC-GUIDE-1.3)."""
        # "How much do they earn?" means little alone, so the version naming the subject counts double. The plain
        # version stays in, for a follow-up that changes the subject.
        queries = [question, *[f"{subject}: {question}"] * 2] if subject else [question]
        rankings = []
        for query in queries:
            if method in ("keyword", "combined"):
                rankings.append(self._by_keyword(query))
            if method in ("meaning", "combined"):
                rankings.append(self._by_meaning(query))
        return [self._store.passages[i] for i in _fuse(rankings)[:limit]]

    def _by_keyword(self, query: str) -> list[int]:
        words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in _STOPWORDS]
        if not words:
            return []
        match = " OR ".join(f'"{w}"' for w in dict.fromkeys(words))
        db = self._store.connect()
        try:
            rows = db.execute(
                "SELECT rowid FROM passage_fts WHERE passage_fts MATCH ? "
                "ORDER BY bm25(passage_fts, 4.0, 2.0, 1.0), rowid LIMIT ?",
                (match, _CANDIDATES),
            )
            return [r[0] - 1 for r in rows]
        finally:
            db.close()

    def _by_meaning(self, query: str) -> list[int]:
        scores = self._store.embeddings @ self._embed(query)
        return [int(i) for i in np.argsort(-scores, kind="stable")[:_CANDIDATES]]


def _fuse(rankings: Iterable[list[int]]) -> list[int]:
    """Reciprocal rank fusion: a passage high in either ranking beats one middling in both."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking):
            scores[item] = scores.get(item, 0.0) + 1 / (_RRF_K + rank + 1)
    return sorted(scores, key=lambda i: (-scores[i], i))
