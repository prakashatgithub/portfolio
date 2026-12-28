"""Matches interest areas to careers. No model call, so the same choices give the same list."""

from __future__ import annotations

from collections.abc import Collection

from .models import CareerMatch, Education, InterestArea
from .store import Store

MAX_AREAS = 3
MAX_MATCHES = 10


class NoInterestAreaError(ValueError):
    """AC-GUIDE-2.3. The message is shown to the student."""


def match_careers(
    store: Store, areas: Collection[InterestArea], most_education: Education = Education.DOCTORAL
) -> list[CareerMatch]:
    """AC-GUIDE-2.1, 2.2 and 2.4."""
    chosen = [a for a in InterestArea if a in areas]
    if not chosen:
        raise NoInterestAreaError("Pick at least one thing you enjoy.")
    if len(chosen) > MAX_AREAS:
        raise ValueError(f"Pick up to {MAX_AREAS}.")
    matches = []
    for career in store.careers.values():
        ratings = store.ratings.get(career.id)
        if not ratings or career.typical_education > most_education:
            continue
        # BR-GUIDE-6: average published rating across the chosen areas.
        strength = round(sum(ratings[a] for a in chosen) / len(chosen), 4)
        reason = ", ".join(f"{a.plain.lower()} {ratings[a]:.1f} of 7" for a in chosen)
        matches.append(CareerMatch(career, strength, reason))
    matches.sort(key=lambda m: (-m.strength, m.career.title))
    return matches[:MAX_MATCHES]
