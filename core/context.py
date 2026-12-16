"""The object handed to each project's ``render_demo(ctx)``."""
from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from core import auth, llm
from core.config import Settings, get_settings
from core.registry import Project


@dataclass
class ProjectContext:
    project: Project
    settings: Settings

    @property
    def slug(self) -> str:
        return self.project.slug

    @property
    def path(self):
        return self.project.path

    def require_demo_access(self) -> bool:
        """Show the access-code gate if needed; True when the demo may run."""
        return auth.demo_gate(self.slug)

    def complete(self, messages: list[dict], **kwargs) -> llm.LLMResult | None:
        """Guarded Claude call. Shows a friendly error and returns None if a safeguard refuses it."""
        try:
            return llm.complete(self.slug, messages, access_code_id=auth.demo_code_id(), **kwargs)
        except llm.DemoLimitError as exc:
            st.warning(str(exc))
            return None

    def upload_limit_bytes(self) -> int:
        return self.settings.max_upload_mb * 1024 * 1024


def make_context(project: Project) -> ProjectContext:
    return ProjectContext(project=project, settings=get_settings())
