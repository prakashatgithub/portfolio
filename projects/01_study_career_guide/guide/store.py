"""Reads the snapshot (DATA-MODEL §1). Everything is held in memory except the keyword index."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from .models import Career, Education, InterestArea, Major, Passage, Source

SCHEMA_VERSION = 1


class SnapshotError(RuntimeError):
    """The snapshot is missing, unreadable or of a version this code doesn't know."""


class Store:
    def __init__(self, path: Path):
        if not path.exists():
            raise SnapshotError("The guide's data snapshot is missing.")
        self._uri = f"file:{path.resolve()}?mode=ro&immutable=1"
        try:
            with closing(self.connect()) as db:
                self._load(db)
        except sqlite3.DatabaseError as exc:
            raise SnapshotError("The guide's data snapshot can't be read.") from exc

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._uri, uri=True)
        db.row_factory = sqlite3.Row
        return db

    def _load(self, db: sqlite3.Connection) -> None:
        snapshot = db.execute("SELECT * FROM snapshot").fetchone()
        if snapshot is None or snapshot["schema_version"] != SCHEMA_VERSION:
            raise SnapshotError("The guide's data snapshot has an unknown version.")
        self.date: str = snapshot["id"]
        self.embedding_model: str = snapshot["embedding_model"]
        self.sources = {r["id"]: Source(**dict(r)) for r in db.execute("SELECT * FROM source ORDER BY rowid")}
        self.careers = {r["id"]: _career(r) for r in db.execute("SELECT * FROM career ORDER BY title")}
        self.majors = {r["cip_code"]: Major(**dict(r)) for r in db.execute("SELECT * FROM major")}
        self._majors_of: dict[str, list[str]] = {}
        for r in db.execute("SELECT career_id, cip_code FROM career_major ORDER BY cip_code"):
            self._majors_of.setdefault(r["career_id"], []).append(r["cip_code"])
        self.ratings: dict[str, dict[InterestArea, float]] = {}
        for r in db.execute("SELECT career_id, interest_area, rating FROM interest_rating"):
            self.ratings.setdefault(r["career_id"], {})[InterestArea(r["interest_area"])] = r["rating"]
        self.passages: list[Passage] = []  # position n is rowid n + 1
        vectors = []
        for r in db.execute("SELECT * FROM passage ORDER BY rowid"):
            subject = r["career_id"] or r["cip_code"]
            title = self.careers[subject].title if r["career_id"] else self.majors[subject].title
            self.passages.append(Passage(r["id"], r["source_id"], subject, title, r["section"], r["text"], r["url"]))
            vectors.append(np.frombuffer(r["embedding"], dtype=np.float32))
        self.embeddings = np.vstack(vectors) if vectors else np.zeros((0, 384), dtype=np.float32)

    def majors_of(self, career_id: str) -> list[Major]:
        """Related majors, empty when the sources list none (AC-GUIDE-3.3)."""
        return [self.majors[c] for c in self._majors_of.get(career_id, [])]

    def passages_of(self, subject_id: str, section: str | None = None) -> list[Passage]:
        return [p for p in self.passages if p.subject_id == subject_id and section in (None, p.section)]


def _career(r: sqlite3.Row) -> Career:
    data = dict(r)
    data["soc_codes"] = tuple(data["soc_codes"].split(","))
    data["typical_education"] = Education(data["typical_education"])
    return Career(**data)
