"""The demo screens, driven through Streamlit's test runner with the made-up snapshot and a fake model."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.registry import discover
from scripts import trace_specs

PROJECT = next(p for p in discover() if p.slug == "study-career-guide")


def run_demo(snapshot, reply_with):
    import streamlit as st  # noqa: F401  (the function body is run as a script)

    from core.registry import discover
    from tests.guide.conftest import FakeModel, fake_embed, load, pay_reply

    load("guide.embedding").Embedder = lambda: fake_embed
    project = next(p for p in discover() if p.slug == "study-career-guide")

    class Context:
        path = __import__("pathlib").Path(snapshot)
        complete = FakeModel(pay_reply if reply_with == "pay" else reply_with)

    project.load_module().render_demo(Context())


@pytest.fixture
def demo(tmp_path, snapshot_path, monkeypatch):
    from .conftest import load

    monkeypatch.setattr(load("guide.embedding"), "Embedder", None)  # restored after run_demo replaces it
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "guide.sqlite").write_bytes(snapshot_path.read_bytes())

    def start(reply_with="pay", path=tmp_path):
        app = AppTest.from_function(run_demo, args=(str(path), reply_with), default_timeout=20).run()
        assert not app.exception
        return app

    return start


def all_text(app):
    return "\n".join(e.value for kind in ("markdown", "caption", "info", "error", "success") for e in app.get(kind))


def ask(app, question):
    app.text_area[0].input(question)
    next(b for b in app.button if b.label == "Ask").click().run()
    assert not app.exception
    return app


def test_ac_guide_4_1_citation_opens_to_the_evidence(demo):
    app = ask(demo(), "How much do cloud shepherds earn?")
    evidence = next(e for e in app.expander if e.label.startswith("[1]"))
    assert evidence.label == "[1] Cloud shepherds: pay"
    assert "The median annual wage for cloud shepherds was \\$93,600 in May 2025." in evidence.markdown[0].value
    caption = evidence.caption[0].value
    assert "Source ooh" in caption and "2026-01-01" in caption and "(https://example.gov/c#pay)" in caption


def test_ac_guide_4_2_credits_are_always_visible(demo):
    shown = all_text(demo())
    assert all(f"Credit for {s}." in shown for s in ("ooh", "onet", "cip", "cip_soc"))


def test_ac_guide_1_4_page_says_what_to_change(demo):
    assert "Type a question first." in [e.value for e in ask(demo(), "  ").error]


def test_decline_is_not_shown_as_an_answer_or_an_error(demo):
    app = ask(demo("NOT_COVERED"), "How much do dragon riders earn?")
    assert "My sources don't cover that" in app.info[0].value
    assert not app.error


def match(app, *areas):
    app.get("button_group")[0].set_value(list(areas))
    next(b for b in app.button if b.label == "Show careers").click().run()
    assert not app.exception
    return app


def test_ac_guide_2_3_page_asks_for_an_interest(demo):
    assert "Pick at least one" in match(demo()).error[0].value


def test_ac_guide_3_1_career_shows_route_and_majors_with_sources(demo):
    from .conftest import Area

    app = match(demo(), Area.INVESTIGATIVE)
    top = next(e for e in app.expander if e.label.startswith("1. Cloud shepherds"))
    shown = "\n".join(m.value for m in [*top.markdown, *top.caption])
    assert "need a bachelor's degree in cloud studies" in shown and "https://example.gov/c#how" in shown
    assert "- Cloud Studies" in shown and "https://example.gov/cip_soc" in shown


def test_ac_guide_3_2_says_when_no_degree_is_needed(demo):
    """AC-GUIDE-3.2, BR-GUIDE-4"""
    from .conftest import Area

    app = match(demo(), Area.REALISTIC)
    top = next(e for e in app.expander if e.label.startswith("1. Kite welders"))
    assert "doesn't typically need a college degree" in top.success[0].value
    assert any("paid apprenticeship" in m.value for m in top.markdown)
    degree = next(e for e in app.expander if "Cloud shepherds" in e.label)
    assert not degree.success


def test_ac_guide_3_3_says_when_no_major_is_listed(demo):
    from .conftest import Area

    app = match(demo(), Area.REALISTIC)
    top = next(e for e in app.expander if e.label.startswith("1. Kite welders"))
    assert top.markdown[-1].value == "None is listed in the sources."


def test_missing_snapshot_only_disables_the_demo(demo, tmp_path):
    app = demo(path=tmp_path / "nowhere")
    assert "unavailable" in app.error[0].value


def test_br_guide_5_page_never_asks_who_the_student_is(demo):
    app = demo()
    labels = [w.label for w in [*app.text_area, *app.selectbox, *app.text_input, *app.number_input]]
    assert labels == ["Ask about a career or major", "Most education I'd consider"]
    assert "leave out personal details" in all_text(app)


def test_ac_guide_6_3_spec_and_tests_are_on_the_project_page():
    def page():
        from core.registry import discover
        from views.project import _render_how_built

        _render_how_built(next(p for p in discover() if p.slug == "study-career-guide"))

    app = AppTest.from_function(page, default_timeout=20).run()
    assert not app.exception
    assert [e.label for e in app.expander] == [
        "What it must do",
        "The change that built it",
        "Which tests check each requirement",
    ]
    assert "US-GUIDE-1: Ask a question" in app.expander[0].markdown[0].value
    assert "AC-GUIDE-6.3" in set(app.dataframe[0].value["ID"])


def test_trace_matches_the_spec():
    """Every spec item has a test, and the published table is current."""
    assert trace_specs.main(["--check"]) == 0


def test_trace_finds_items_and_skips_removed_ones():
    text = "- **AC-X-1.1** One\n  line.\n- **BR-X-2** Old. **Removed in CHG-0009**\n\n"
    assert trace_specs.spec_items(text) == {"AC-X-1.1": "One line."}
    assert trace_specs.ids_in_test("test_ac_x_1_1_works", "also BR-X-3") == {"AC-X-1.1", "BR-X-3"}


def test_project_files_are_valid():
    assert json.loads(Path(PROJECT.path / "trace.json").read_text())
    assert PROJECT.read_text("idea.md")
