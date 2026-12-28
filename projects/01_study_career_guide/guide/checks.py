"""BR-GUIDE-2: nothing is shown unless its citations are real and its figures are in them."""

from __future__ import annotations

from collections.abc import Sequence

from core.llm import TextSegment

from .models import Answer, Citation, Passage, Statement
from .text import figures, sentences, split_sentences


def check_answer(segments: Sequence[TextSegment], passages: Sequence[Passage]) -> Answer | None:
    """Keep the statements that pass. None when no cited statement is left (AC-GUIDE-5.5)."""
    text = "".join(s.text for s in segments)
    numbers: dict[str, int] = {}
    kept: list[Statement] = []
    removed = 0
    previous_end = 0
    for start, end in split_sentences(text):
        statement, lead = text[start:end], text[previous_end:start]
        previous_end = end
        cited = _citations_in(segments, start, end, passages)
        if cited is None or not _figures_supported(statement, [p for p, _ in cited]):
            removed += 1
            continue
        citations = tuple(Citation(numbers.setdefault(p.id, len(numbers) + 1), p, quote) for p, quote in cited)
        kept.append(Statement(statement, citations, lead))
    cited_subjects = [c.passage.subject_title for s in kept for c in s.citations]
    if not cited_subjects:
        return None
    subject = max(dict.fromkeys(cited_subjects), key=cited_subjects.count)
    return Answer(tuple(kept), subject, removed)


def _citations_in(
    segments: Sequence[TextSegment], start: int, end: int, passages: Sequence[Passage]
) -> list[tuple[Passage, str]] | None:
    """Passages cited inside a character span. None if any citation isn't to a passage we sent."""
    found: dict[str, tuple[Passage, str]] = {}
    position = 0
    for segment in segments:
        seg_start, position = position, position + len(segment.text)
        if not segment.citations or not text_overlaps(segment.text, seg_start, start, end):
            continue
        for span in segment.citations:
            if not 0 <= span.result_index < len(passages):
                return None
            passage = passages[span.result_index]
            if _squash(span.cited_text) not in _squash("".join(sentences(passage.text))):
                return None
            found.setdefault(passage.id, (passage, span.cited_text))
    return list(found.values())


def text_overlaps(segment: str, seg_start: int, start: int, end: int) -> bool:
    """True if the visible part of the segment (not just its edge spaces) lies within the span."""
    lo, hi = max(seg_start, start), min(seg_start + len(segment), end)
    return lo < hi and bool(segment[lo - seg_start : hi - seg_start].strip(" .,;:\n"))


def _figures_supported(statement: str, cited: Sequence[Passage]) -> bool:
    wanted = figures(statement)
    if not cited and statement.rstrip("*").endswith(":"):
        wanted = {f for f in wanted if f > 12}  # "Here are three careers:" counts the list, not the world
    available: set[float] = set()
    for passage in cited:
        available |= figures(f"{passage.subject_title}. {passage.text}")
    return wanted <= available


def _squash(text: str) -> str:
    return "".join(text.split())
