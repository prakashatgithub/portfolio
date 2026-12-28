"""Link each acceptance criterion and business rule to the tests that name it (TESTING-GUIDANCE §2).

python -m scripts.trace_specs           # rewrite each project's trace.json
python -m scripts.trace_specs --check   # fail if an item has no test or trace.json is out of date
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

from core.registry import discover

ROOT = Path(__file__).resolve().parent.parent
_ITEM = re.compile(r"^- \*\*((?:AC|BR)-[A-Z]+-[\d.]*\d)\*\* (.+?)(?=\n- |\n\n|\n#|\Z)", re.M | re.S)
_ID = re.compile(r"\b(?:AC|BR)-[A-Z]+-\d+(?:\.\d+)?\b")


def spec_items(text: str) -> dict[str, str]:
    """Current items and their wording. Items marked Removed are skipped."""
    return {i: " ".join(t.split()) for i, t in _ITEM.findall(text) if "Removed in CHG-" not in t}


def ids_in_test(name: str, docstring: str) -> set[str]:
    """IDs from a docstring, or from a name such as test_ac_guide_2_3_requires_an_area."""
    ids = set(_ID.findall(docstring))
    if m := re.match(r"test_ac_([a-z]+)_(\d+)_(\d+)", name):
        ids.add(f"AC-{m[1].upper()}-{m[2]}.{m[3]}")
    elif m := re.match(r"test_br_([a-z]+)_(\d+)", name):
        ids.add(f"BR-{m[1].upper()}-{m[2]}")
    return ids


def tests_by_id(folder: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in sorted(folder.rglob("test_*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                for item in ids_in_test(node.name, ast.get_docstring(node) or ""):
                    found.setdefault(item, []).append(node.name)
    return found


def main(argv: list[str]) -> int:
    check, failed = "--check" in argv, False
    tests = tests_by_id(ROOT / "tests")
    for project in discover():
        if not project.spec:
            continue
        items = spec_items((ROOT / "specs" / "business" / project.spec / "README.md").read_text(encoding="utf-8"))
        trace = {i: {"text": t, "tests": tests.get(i, [])} for i, t in items.items()}
        for item in (i for i, v in trace.items() if not v["tests"]):
            print(f"{item} has no test", file=sys.stderr)
            failed = True
        out, text = project.path / "trace.json", json.dumps(trace, indent=2, ensure_ascii=False) + "\n"
        if check and (not out.exists() or out.read_text(encoding="utf-8") != text):
            print(f"{out.relative_to(ROOT)} is out of date. Run: python -m scripts.trace_specs", file=sys.stderr)
            failed = True
        elif not check:
            out.write_text(text, encoding="utf-8")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
