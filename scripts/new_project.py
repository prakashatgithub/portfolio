"""Scaffold a new project folder from projects/_template.

    python -m scripts.new_project 08_claims_fraud "Claims Fraud Detection" --category "Machine learning"
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "projects" / "_template"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="folder name, e.g. 08_claims_fraud (the number sets the default order)")
    ap.add_argument("title")
    ap.add_argument("--category", default="AI")
    ap.add_argument("--tagline", default="One-line summary of the project.")
    args = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9_]+", args.folder):
        print("folder must be lowercase letters, digits and underscores", file=sys.stderr)
        return 1
    dest = ROOT / "projects" / args.folder
    if dest.exists():
        print(f"{dest} already exists", file=sys.stderr)
        return 1
    shutil.copytree(TEMPLATE, dest, ignore=shutil.ignore_patterns("README.md", "__pycache__"))

    m = re.match(r"(\d+)_(.+)", args.folder)
    order = int(m.group(1)) if m else 100
    slug = (m.group(2) if m else args.folder).replace("_", "-")
    manifest = dest / "manifest.yaml"
    text = manifest.read_text()
    for key, value in {
        "title": args.title, "slug": slug, "order": str(order), "category": args.category,
        "tagline": f'"{args.tagline}"', "status": "in_progress", "tags": "[]", "scenario": '""',
    }.items():
        text = re.sub(rf"^{key}:.*?(\s+#.*)?$", lambda mt: f"{key}: {value}{mt.group(1) or ''}", text,
                      count=1, flags=re.M)
    manifest.write_text(text)
    print(f"Created {dest.relative_to(ROOT)}. Edit manifest.yaml, idea.md, metrics.json and page.py, then push.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
