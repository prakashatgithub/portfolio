"""Reads the O*NET and NCES downloads. The Handbook has its own reader in handbook.py."""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path
from statistics import fmean

from ..models import Career, InterestArea, Major

_SIX_DIGIT = re.compile(r"\d\d\.\d{4}")
# Basic skills, leisure, high school diplomas, and medical residencies: CIP series that aren't college majors.
_NOT_MAJORS = {"32", "33", "34", "35", "36", "37", "53", "60", "61"}


def read_interest_ratings(path: Path) -> dict[str, dict[InterestArea, float]]:
    """O*NET occupational interests by 6-digit SOC code, averaged over its detailed occupations."""
    values: dict[str, dict[InterestArea, list[float]]] = defaultdict(lambda: defaultdict(list))
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["Scale ID"] == "OI":
                values[row["O*NET-SOC Code"][:7]][InterestArea(row["Element Name"])].append(float(row["Data Value"]))
    return {
        soc: {a: fmean(by_area[a]) for a in InterestArea}
        for soc, by_area in values.items()
        if set(by_area) == set(InterestArea)
    }


def ratings_for(
    careers: list[Career], by_soc: dict[str, dict[InterestArea, float]]
) -> dict[str, dict[InterestArea, float]]:
    """A career's rating is the mean over its SOC codes. Careers with none are left out."""
    out = {}
    for career in careers:
        rated = [by_soc[s] for s in career.soc_codes if s in by_soc]
        if rated:
            out[career.id] = {a: round(fmean(r[a] for r in rated), 4) for a in InterestArea}
    return out


def read_majors(path: Path) -> list[Major]:
    """Current 6-digit CIP codes for college majors, with their published definitions."""
    majors = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            code = row["CIPCode"].strip('="')
            definition = " ".join(row["CIPDefinition"].split())
            retired = re.match(r"(moved from|deleted)\b", definition, re.I)
            if _SIX_DIGIT.fullmatch(code) and definition and not retired and code[:2] not in _NOT_MAJORS:
                majors.append(Major(code, row["CIPTitle"].strip().rstrip("."), definition))
    return majors


def read_crosswalk(path: Path) -> dict[str, set[str]]:
    """SOC code to related CIP codes, from the NCES/BLS crosswalk workbook."""
    import openpyxl

    sheet = openpyxl.load_workbook(path)["CIP-SOC"]
    related: dict[str, set[str]] = defaultdict(set)
    for cip, _, soc, _ in sheet.iter_rows(min_row=2, max_col=4, values_only=True):
        if _SIX_DIGIT.fullmatch(str(cip)) and not str(soc).startswith("99-"):
            related[str(soc)].add(str(cip))
    return related


def career_majors(careers: list[Career], related: dict[str, set[str]], majors: list[Major]) -> list[tuple[str, str]]:
    known = {m.cip_code for m in majors}
    return sorted({(c.id, cip) for c in careers for soc in c.soc_codes for cip in related.get(soc, ()) if cip in known})
