"""Splitting text into sentences and reading the figures in it."""

from __future__ import annotations

import re

_ABBREVIATION = re.compile(r"(?:\b(?:U\.S|e\.g|i\.e|Dr|Mr|Ms|Mrs|St|vs|etc|Ph\.D|No)|\b[A-Z])\.$")
_BREAK = re.compile(r"\n+|(?<=[.!?])[\"”’)]?\s+(?=[\"“(*A-Z0-9$-])")


def split_sentences(text: str) -> list[tuple[int, int]]:
    """Character spans of each sentence or line, without surrounding whitespace."""
    spans: list[tuple[int, int]] = []
    start = 0
    for match in _BREAK.finditer(text):
        if "\n" not in match.group() and _ABBREVIATION.search(text[start : match.start()]):
            continue
        end = match.start() + len(match.group().rstrip())
        spans.append((start, max(end, match.start())))
        start = match.end()
    spans.append((start, len(text)))
    out = []
    for s, e in spans:
        piece = text[s:e]
        if piece.strip():
            out.append((s + len(piece) - len(piece.lstrip()), e - len(piece) + len(piece.rstrip())))
    return out


def sentences(text: str) -> list[str]:
    return [text[s:e] for s, e in split_sentences(text)]


_WORDS = {w: str(i) for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
_SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "billion": 1e9}
_NUMBER = re.compile(r"(?<![\w.])\$?(\d[\d,]*(?:\.\d+)?)(?:\s?(thousand|million|billion)\b|([km])\b)?", re.I)
_LIST_MARKER = re.compile(r"^\s*(?:[-*]\s+)?\d+[.)]\s+")


def figures(text: str) -> set[float]:
    """Every number in the text, so that $93,600, 93,600 and $93.6K are the same figure."""
    text = _LIST_MARKER.sub("", text)
    text = re.sub(r"\b(" + "|".join(_WORDS) + r")\b", lambda m: _WORDS[m.group().lower()], text, flags=re.I)
    found = set()
    for number, scale, suffix in _NUMBER.findall(text):
        value = float(number.rstrip(",").replace(",", "")) * _SCALE.get((scale or suffix).lower(), 1)
        found.add(round(value, 4))
    return found
