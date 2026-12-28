"""Writes the snapshot (DATA-MODEL §1) and refuses to write a broken one (§3)."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable, Sequence
from dataclasses import astuple, dataclass, field
from pathlib import Path

import numpy as np

from ..models import Career, InterestArea, Major, Source
from ..store import SCHEMA_VERSION
from ..text import sentences

MIN_WORDS, TARGET_WORDS, MAX_WORDS = 40, 180, 300

_SCHEMA = """
CREATE TABLE snapshot (id TEXT PRIMARY KEY, schema_version INT NOT NULL, embedding_model TEXT NOT NULL);
CREATE TABLE source (id TEXT PRIMARY KEY, name TEXT NOT NULL, publisher TEXT NOT NULL, edition TEXT NOT NULL,
  url TEXT NOT NULL, license TEXT NOT NULL, credit TEXT NOT NULL, retrieved_on TEXT NOT NULL, sha256 TEXT NOT NULL);
CREATE TABLE career (id TEXT PRIMARY KEY, title TEXT NOT NULL, soc_codes TEXT NOT NULL, summary TEXT NOT NULL,
  median_pay_usd INT, pay_note TEXT NOT NULL, pay_year INT, typical_education INT NOT NULL, growth_pct REAL,
  growth_period TEXT NOT NULL, url TEXT NOT NULL,
  CHECK (median_pay_usd IS NULL OR pay_year IS NOT NULL));
CREATE TABLE major (cip_code TEXT PRIMARY KEY, title TEXT NOT NULL, definition TEXT NOT NULL);
CREATE TABLE career_major (career_id TEXT NOT NULL REFERENCES career, cip_code TEXT NOT NULL REFERENCES major,
  PRIMARY KEY (career_id, cip_code));
CREATE TABLE interest_rating (career_id TEXT NOT NULL REFERENCES career, interest_area TEXT NOT NULL,
  rating REAL NOT NULL CHECK (rating BETWEEN 1 AND 7), PRIMARY KEY (career_id, interest_area));
CREATE TABLE passage (id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES source,
  career_id TEXT REFERENCES career, cip_code TEXT REFERENCES major, section TEXT NOT NULL, text TEXT NOT NULL,
  url TEXT NOT NULL, embedding BLOB NOT NULL, CHECK ((career_id IS NULL) <> (cip_code IS NULL)));
CREATE VIRTUAL TABLE passage_fts USING fts5(title, section, text, tokenize = 'porter unicode61');
"""


class BuildError(RuntimeError):
    """The sources didn't produce a usable snapshot."""


@dataclass(frozen=True)
class Section:
    """One published section. ``paragraphs`` keep the published wording."""

    source_id: str
    subject_id: str
    name: str
    paragraphs: tuple[str, ...]
    url: str


@dataclass
class SnapshotData:
    date: str
    embedding_model: str
    sources: list[Source]
    careers: list[Career]
    majors: list[Major]
    career_majors: list[tuple[str, str]]
    ratings: dict[str, dict[InterestArea, float]]
    sections: list[Section] = field(default_factory=list)


def split_passages(paragraphs: Sequence[str]) -> list[str]:
    """Join short paragraphs and split long ones, giving 40 to 300 words except for short sections."""
    pieces: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph.split()) <= TARGET_WORDS:
            pieces.append(paragraph)
        else:
            pieces += _pack(sentences(paragraph), " ")
    passages = _pack([p for p in pieces if p.strip()], "\n")
    if len(passages) > 1 and len(passages[-1].split()) < MIN_WORDS:
        joined = f"{passages[-2]}\n{passages[-1]}"
        if len(joined.split()) <= MAX_WORDS:
            passages[-2:] = [joined]
    return passages


def _pack(parts: Sequence[str], joiner: str) -> list[str]:
    out: list[str] = []
    for part in parts:
        if out and len(out[-1].split()) + len(part.split()) <= TARGET_WORDS:
            out[-1] += joiner + part
        elif out and len(out[-1].split()) < MIN_WORDS and len(out[-1].split()) + len(part.split()) <= MAX_WORDS:
            out[-1] += joiner + part
        else:
            out.append(part)
    return out


def write_snapshot(
    data: SnapshotData, path: Path, embed_many: Callable[[list[str]], list[np.ndarray]]
) -> dict[str, int]:
    """Replace the snapshot as a whole. Returns the counts to report."""
    _check(data)
    titles = {c.id: c.title for c in data.careers} | {m.cip_code: m.title for m in data.majors}
    career_ids = {c.id for c in data.careers}
    rows = [
        (f"{s.source_id}:{s.subject_id}:{re.sub(r'[^a-z0-9]+', '-', s.name.lower())}:{n}", s, text)
        for s in data.sections
        for n, text in enumerate(split_passages(s.paragraphs), 1)
    ]
    vectors = embed_many([f"{titles[s.subject_id]}. {s.name.replace('-', ' ')}. {text}" for _, s, text in rows])

    tmp = path.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    tmp.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(tmp)
    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(_SCHEMA)
        db.execute("INSERT INTO snapshot VALUES (?, ?, ?)", (data.date, SCHEMA_VERSION, data.embedding_model))
        db.executemany("INSERT INTO source VALUES (?,?,?,?,?,?,?,?,?)", map(astuple, data.sources))
        db.executemany(
            "INSERT INTO career VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    c.id,
                    c.title,
                    ",".join(c.soc_codes),
                    c.summary,
                    c.median_pay_usd,
                    c.pay_note,
                    c.pay_year,
                    int(c.typical_education),
                    c.growth_pct,
                    c.growth_period,
                    c.url,
                )
                for c in data.careers
            ],
        )
        db.executemany("INSERT INTO major VALUES (?,?,?)", map(astuple, data.majors))
        db.executemany("INSERT INTO career_major VALUES (?,?)", sorted(set(data.career_majors)))
        db.executemany(
            "INSERT INTO interest_rating VALUES (?,?,?)",
            [
                (career, area.value, value)
                for career, by_area in sorted(data.ratings.items())
                for area, value in by_area.items()
            ],
        )
        for rowid, ((pid, s, text), vector) in enumerate(zip(rows, vectors, strict=True), 1):
            career, major = (s.subject_id, None) if s.subject_id in career_ids else (None, s.subject_id)
            db.execute(
                "INSERT INTO passage VALUES (?,?,?,?,?,?,?,?)",
                (pid, s.source_id, career, major, s.name, text, s.url, vector.astype(np.float32).tobytes()),
            )
            db.execute(
                "INSERT INTO passage_fts (rowid, title, section, text) VALUES (?,?,?,?)",
                (rowid, titles[s.subject_id], s.name.replace("-", " "), text),
            )
        db.commit()
        db.execute("VACUUM")
    except sqlite3.IntegrityError as exc:
        raise BuildError(f"The data breaks a rule: {exc}") from exc
    finally:
        db.close()
    tmp.replace(path)
    with_majors = {career for career, _ in data.career_majors}
    return {
        "careers": len(data.careers),
        "majors": len(data.majors),
        "passages": len(rows),
        "careers without interest ratings": len(career_ids - data.ratings.keys()),
        "careers without related majors": len(career_ids - with_majors),
    }


def _check(data: SnapshotData) -> None:
    for name, rows in (
        ("careers", data.careers),
        ("majors", data.majors),
        ("related majors", data.career_majors),
        ("interest ratings", data.ratings),
    ):
        if not rows:
            raise BuildError(f"No {name} were read.")
    used = {s.source_id for s in data.sections}
    for needed in ("ooh", "cip"):
        if needed not in used:
            raise BuildError(f"No passages were read from {needed}.")
    for career in data.careers:
        if not (career.id and career.title and career.soc_codes and career.summary and career.url):
            raise BuildError(f"Career {career.id or career.title!r} has an empty required field.")
    for career_id, by_area in data.ratings.items():
        if set(by_area) != set(InterestArea):
            raise BuildError(f"{career_id} doesn't have all six interest ratings.")
