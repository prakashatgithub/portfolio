"""A small made-up snapshot. None of these careers, figures or majors are real."""

from __future__ import annotations

import importlib
import re
import zlib

import numpy as np
import pytest

from core.llm import CitedSpan, LLMResult, TextSegment

PKG = "projects.01_study_career_guide"


def load(name: str):
    return importlib.import_module(f"{PKG}.{name}")


models, snapshot = load("guide.models"), load("guide.build.snapshot")
Area, Education = models.InterestArea, models.Education


def fake_embed(text: str) -> np.ndarray:
    """Words hashed into a vector, so texts that share words are close."""
    vector = np.full(384, 1e-3, dtype=np.float32)
    for word in re.findall(r"[a-z]+", text.lower()):
        vector[zlib.crc32(word.encode()) % 384] += 1
    return (vector / np.linalg.norm(vector)).astype(np.float32)


def career(cid, title, soc, pay, education, **kw):
    defaults = dict(
        summary=f"{title} do made-up work.",
        pay_note="",
        pay_year=2025,
        growth_pct=5.0,
        growth_period="2025-35",
        url=f"https://example.gov/{cid}",
    )
    return models.Career(
        id=cid, title=title, soc_codes=(soc,), median_pay_usd=pay, typical_education=education, **(defaults | kw)
    )


def make_data(**changes):
    def source(sid):
        return models.Source(
            sid,
            f"Source {sid}",
            "Test Agency",
            "1.0",
            f"https://example.gov/{sid}",
            "Public domain",
            f"Credit for {sid}.",
            "2026-01-01",
            "0" * 64,
        )

    section = snapshot.Section
    data = dict(
        date="2026-01-01",
        embedding_model="fake",
        sources=[source(s) for s in ("ooh", "onet", "cip", "cip_soc")],
        careers=[
            career("cloud-shepherds", "Cloud shepherds", "10-0001", 93600, Education.BACHELOR),
            career("kite-welders", "Kite welders", "10-0002", 51000, Education.HIGH_SCHOOL),
            career(
                "moon-gardeners",
                "Moon gardeners",
                "10-0003",
                None,
                Education.DOCTORAL,
                pay_note="$239,200 or more a year",
            ),
            career("map-singers", "Map singers", "10-0004", 40000, Education.NONE),
        ],
        majors=[
            models.Major("99.0001", "Cloud Studies", "A program that focuses on herding clouds."),
            models.Major("99.0002", "Lunar Botany", "A program that focuses on plants on the moon."),
        ],
        career_majors=[("cloud-shepherds", "99.0001"), ("moon-gardeners", "99.0002")],
        ratings={
            "cloud-shepherds": dict(zip(Area, (2, 6, 3, 4, 1, 1), strict=True)),
            "kite-welders": dict(zip(Area, (7, 2, 3, 1, 1, 2), strict=True)),
            "moon-gardeners": dict(zip(Area, (4, 6, 3, 1, 1, 2), strict=True)),
        },
        sections=[
            section(
                "ooh",
                "cloud-shepherds",
                "pay",
                ("The median annual wage for cloud shepherds was $93,600 in May 2025.",),
                "https://example.gov/c#pay",
            ),
            section(
                "ooh",
                "cloud-shepherds",
                "what-they-do",
                ("Cloud shepherds guide clouds toward dry farms. The work is outdoors with animals.",),
                "https://example.gov/c#do",
            ),
            section(
                "ooh",
                "cloud-shepherds",
                "how-to-become-one",
                ("Cloud shepherds typically need a bachelor's degree in cloud studies.",),
                "https://example.gov/c#how",
            ),
            section(
                "ooh",
                "kite-welders",
                "pay",
                ("The median annual wage for kite welders was $51,000 in May 2025.",),
                "https://example.gov/k#pay",
            ),
            section(
                "ooh",
                "kite-welders",
                "how-to-become-one",
                ("Kite welders learn on the job in a paid apprenticeship that lasts four years.",),
                "https://example.gov/k#how",
            ),
            section(
                "cip",
                "99.0001",
                "definition",
                ("A program that focuses on herding clouds.",),
                "https://example.gov/cip",
            ),
        ],
    )
    return snapshot.SnapshotData(**(data | changes))


@pytest.fixture(scope="session")
def snapshot_path(tmp_path_factory):
    path = tmp_path_factory.mktemp("snapshot") / "guide.sqlite"
    snapshot.write_snapshot(make_data(), path, lambda texts: [fake_embed(t) for t in texts])
    return path


@pytest.fixture(scope="session")
def store(snapshot_path):
    return load("guide.store").Store(snapshot_path)


@pytest.fixture(scope="session")
def search(store):
    return load("guide.search").PassageSearch(store, fake_embed)


class FakeModel:
    """Stands in for ctx.complete. ``reply`` is text, or a function of the passages it was sent."""

    def __init__(self, reply, stop_reason="end_turn"):
        self.reply, self.stop_reason, self.calls = reply, stop_reason, []

    def __call__(self, messages, **kwargs):
        self.calls.append((messages, kwargs))
        if self.reply is None:
            return None
        sent = [b for b in messages[-1]["content"] if b["type"] == "search_result"]
        segments = [TextSegment(self.reply)] if isinstance(self.reply, str) else self.reply(sent)
        return LLMResult("".join(s.text for s in segments), "fake", 10, 5, 0.0, self.stop_reason, segments)


def quote(sent, containing: str):
    """A citation to the first sent passage whose text contains the words."""
    for index, block in enumerate(sent):
        for part in block["content"]:
            if containing in part["text"]:
                return CitedSpan(index, part["text"])
    raise AssertionError(f"no passage contains {containing!r}")


def pay_reply(sent):
    return [TextSegment("Cloud shepherds had a national median of $93,600 in 2025.", (quote(sent, "$93,600"),))]
