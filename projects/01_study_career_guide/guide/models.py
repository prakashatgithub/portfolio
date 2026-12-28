"""Domain objects for the study and career guide. Names follow specs/GLOSSARY.md."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum, StrEnum


class InterestArea(StrEnum):
    """BR-GUIDE-6."""

    REALISTIC = "Realistic"
    INVESTIGATIVE = "Investigative"
    ARTISTIC = "Artistic"
    SOCIAL = "Social"
    ENTERPRISING = "Enterprising"
    CONVENTIONAL = "Conventional"

    @property
    def plain(self) -> str:
        return {
            "Realistic": "Building and fixing",
            "Investigative": "Investigating",
            "Artistic": "Creating",
            "Social": "Helping people",
            "Enterprising": "Leading and persuading",
            "Conventional": "Organizing",
        }[self.value]


class Education(IntEnum):
    """Typical entry-level education, lowest first (DATA-MODEL §3)."""

    NONE = 0
    HIGH_SCHOOL = 1
    SOME_COLLEGE = 2
    CERTIFICATE = 3
    ASSOCIATE = 4
    BACHELOR = 5
    MASTER = 6
    DOCTORAL = 7

    @property
    def label(self) -> str:
        return (
            "No formal credential",
            "High school diploma or equivalent",
            "Some college, no degree",
            "Postsecondary certificate",
            "Associate's degree",
            "Bachelor's degree",
            "Master's degree",
            "Doctoral or professional degree",
        )[self.value]


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    publisher: str
    edition: str
    url: str
    license: str
    credit: str
    retrieved_on: str
    sha256: str


@dataclass(frozen=True)
class Career:
    id: str
    title: str
    soc_codes: tuple[str, ...]
    summary: str
    median_pay_usd: int | None
    pay_note: str
    pay_year: int | None
    typical_education: Education
    growth_pct: float | None
    growth_period: str
    url: str

    @property
    def pay_label(self) -> str:
        """BR-GUIDE-7: national median, always with its year."""
        if self.median_pay_usd is not None:
            return f"${self.median_pay_usd:,} a year (national median, {self.pay_year})"
        return f"{self.pay_note} ({self.pay_year})" if self.pay_note and self.pay_year else "Not published"


@dataclass(frozen=True)
class Major:
    cip_code: str
    title: str
    definition: str


@dataclass(frozen=True)
class Passage:
    id: str
    source_id: str
    subject_id: str  # career id or CIP code
    subject_title: str
    section: str
    text: str
    url: str


@dataclass(frozen=True)
class Citation:
    number: int
    passage: Passage
    cited_text: str


@dataclass(frozen=True)
class Statement:
    """One sentence of an answer. ``lead`` is the whitespace that comes before it."""

    text: str
    citations: tuple[Citation, ...] = ()
    lead: str = ""


@dataclass(frozen=True)
class Answer:
    statements: tuple[Statement, ...]
    subject_title: str  # what a follow-up refers to
    removed: int = 0  # statements dropped by BR-GUIDE-2

    @property
    def text(self) -> str:
        return "".join(s.lead + s.text for s in self.statements).strip()

    @property
    def citations(self) -> list[Citation]:
        seen: dict[int, Citation] = {}
        for statement in self.statements:
            for citation in statement.citations:
                seen.setdefault(citation.number, citation)
        return [seen[n] for n in sorted(seen)]


class DeclineReason(StrEnum):
    NOT_COVERED = "not_covered"
    OFF_TOPIC = "off_topic"
    CARE = "care"


@dataclass(frozen=True)
class Decline:
    reason: DeclineReason
    message: str


@dataclass(frozen=True)
class Turn:
    """An earlier question and its answer in the same visit."""

    question: str
    answer: Answer


@dataclass(frozen=True)
class CareerMatch:
    career: Career
    strength: float
    reason: str
