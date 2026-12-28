"""Discovers projects: every folder under ``projects/`` with a ``manifest.yaml``."""
from __future__ import annotations

import importlib.util
import json
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType

import yaml

PROJECTS_DIR = Path(__file__).resolve().parent.parent / "projects"


@dataclass
class Project:
    slug: str
    path: Path
    title: str
    order: int = 100
    icon: str = ":material/science:"
    tagline: str = ""
    scenario: str = ""
    category: str = ""
    status: str = "coming_soon"  # coming_soon | in_progress | live
    youtube_url: str = ""
    tags: list[str] = field(default_factory=list)
    uses_llm: bool = False
    github_url: str = ""
    spec: str = ""  # folder in specs/business; shows the "How it was built" section
    change: str = ""  # change spec that built it, e.g. 0001-initial

    @property
    def is_live(self) -> bool:
        return self.status == "live"

    def read_text(self, name: str) -> str:
        p = self.path / name
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def metrics(self) -> dict:
        p = self.path / "metrics.json"
        if not p.exists():
            return {}
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            return {}

    def trace(self) -> dict[str, dict]:
        """Spec items and the tests that check them, written by scripts/trace_specs.py."""
        text = self.read_text("trace.json")
        return json.loads(text) if text else {}

    def load_module(self) -> ModuleType | None:
        page = self.path / "page.py"
        if not page.exists():
            return None
        spec = importlib.util.spec_from_file_location(f"projects.{self.slug}.page", page)
        assert spec is not None  # the file exists and ends in .py
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)  # type: ignore[union-attr]
        return module


def _slugify(name: str) -> str:
    name = name.split("_", 1)[1] if name[:2].isdigit() and "_" in name else name
    return name.replace("_", "-").lower()


def discover(projects_dir: Path = PROJECTS_DIR, include_template: bool = False) -> list[Project]:
    """Folders starting with ``_`` or ``.`` are skipped, except ``_template`` when asked for."""
    projects: list[Project] = []
    if not projects_dir.exists():
        return projects
    for folder in sorted(p for p in projects_dir.iterdir() if p.is_dir()):
        if folder.name.startswith(("_", ".")) and not (include_template and folder.name == "_template"):
            continue
        manifest = folder / "manifest.yaml"
        if not manifest.exists():
            continue
        data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
        known = {f for f in Project.__dataclass_fields__ if f not in {"slug", "path"}}
        kwargs = {k: v for k, v in data.items() if k in known}
        kwargs.setdefault("title", folder.name)
        projects.append(Project(slug=data.get("slug") or _slugify(folder.name), path=folder, **kwargs))
    return sorted(projects, key=lambda p: (p.order, p.title))
