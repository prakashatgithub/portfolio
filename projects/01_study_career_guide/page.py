"""The guide's demo. Layout only: the rules live in guide/."""

from __future__ import annotations

import importlib

import streamlit as st

_PACKAGE = "projects.01_study_career_guide.guide"  # the folder name starts with a digit, so no import statement
_KEY = "study-career-guide:"
EXAMPLES = (
    "What does a marine biologist do all day?",
    "How do I become an electrician?",
    "Which careers use both art and computers?",
)


def _module(name: str):
    return importlib.import_module(f"{_PACKAGE}.{name}")


@st.cache_resource(show_spinner="Loading the career data…")
def load_guide(path: str):
    """The store and search index, loaded once per process."""
    from pathlib import Path

    store = _module("store").Store(Path(path))
    return store, _module("search").PassageSearch(store, _module("embedding").Embedder())


def render_demo(ctx) -> None:
    try:
        store, search = load_guide(str(ctx.path / "data" / "guide.sqlite"))
    except (_module("store").SnapshotError, _module("embedding").EmbeddingModelError):
        st.error("This demo is unavailable right now. The rest of the site still works.")
        return
    ask_tab, interests_tab = st.tabs(["Ask", "Start from interests"])
    with ask_tab:
        _render_ask(ctx, store, search)
    with interests_tab:
        _render_interests(store)
    _render_credits(store)


# ------------------------------------------------------------------- ask ----
def _render_ask(ctx, store, search) -> None:
    turns = st.session_state.setdefault(_KEY + "turns", [])
    st.caption(
        "Your question is sent to Anthropic's Claude to be answered. This site doesn't keep it after your visit. "
        "Please leave out personal details."
    )
    chosen = None
    for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES, strict=True):
        if column.button(example, key=_KEY + example, width="stretch"):
            chosen = example
    with st.form(_KEY + "form", clear_on_submit=True):
        typed = st.text_area("Ask about a career or major", height=80, key=_KEY + "question")
        if st.form_submit_button("Ask", type="primary"):
            chosen = typed
    if chosen is not None:
        _ask(ctx, store, search, turns, chosen)
    for question, reply in reversed(turns):
        with st.container(border=True):
            st.markdown(f"**{_escape(question)}**")
            _render_reply(reply, store)


def _ask(ctx, store, search, turns: list, question: str) -> None:
    answer, models = _module("answer"), _module("models")
    history = [models.Turn(q, r) for q, r in turns if isinstance(r, models.Answer)]
    try:
        with st.spinner("Checking the sources…"):
            reply = answer.ask(question, store=store, search=search, complete=ctx.complete, history=history)
    except answer.QuestionError as exc:
        st.error(str(exc))
        return
    if reply is not None:  # None: a limit was reached and ctx.complete has said so
        turns.append((question.strip(), reply))


def _render_reply(reply, store) -> None:
    models = _module("models")
    if isinstance(reply, models.Decline):
        care = reply.reason is models.DeclineReason.CARE
        st.info(reply.message, icon=":material/favorite:" if care else ":material/help:")
        return
    st.markdown(
        "".join(s.lead + _escape(s.text) + "".join(f" **[{c.number}]**" for c in s.citations) for s in reply.statements)
    )
    if reply.removed:
        st.caption("Part of this answer was left out because it couldn't be matched to a source.")
    for citation in reply.citations:
        with st.expander(f"[{citation.number}] {_escape(_passage_title(citation.passage))}"):
            _render_passage(citation.passage, store)


def _render_passage(passage, store) -> None:
    source = store.sources[passage.source_id]
    st.markdown("\n".join("> " + line for line in _escape(passage.text).replace("\n", "\n\n").split("\n")))
    st.caption(
        f"{source.name}, {source.publisher} ({source.edition}). Copied {store.date}. "
        f"[Open the original page]({passage.url})"
    )


# ------------------------------------------------------------- interests ----
def _render_interests(store) -> None:
    models, interests = _module("models"), _module("interests")
    areas = st.pills(
        "What do you enjoy? Pick up to three.",
        list(models.InterestArea),
        selection_mode="multi",
        format_func=lambda a: a.plain,
        key=_KEY + "areas",
    )
    most = st.selectbox(
        "Most education I'd consider",
        list(models.Education),
        index=len(models.Education) - 1,
        format_func=lambda e: e.label,
        key=_KEY + "education",
    )
    if st.button("Show careers", type="primary", key=_KEY + "match"):
        st.session_state[_KEY + "choices"] = (tuple(areas), most)
    if _KEY + "choices" not in st.session_state:
        return
    chosen, most = st.session_state[_KEY + "choices"]
    try:
        matches = interests.match_careers(store, chosen, most)
    except ValueError as exc:
        st.error(str(exc))
        return
    if not matches:
        st.info("No career in the sources fits those choices. Try allowing more education.")
    for n, match in enumerate(matches, 1):
        career = match.career
        with st.expander(f"{n}. {career.title} · {career.typical_education.label} · {_escape(career.pay_label)}"):
            st.caption(f"Why it matched: {match.reason}")
            _render_career(career, store)


def _render_career(career, store) -> None:
    models = _module("models")
    st.markdown(_escape(career.summary))
    st.markdown(
        f"- **Typical pay:** {_escape(career.pay_label)}\n"
        f"- **Typical education to start:** {career.typical_education.label}\n"
        + (
            f"- **Job growth:** {career.growth_pct:g}% ({career.growth_period})\n"
            if career.growth_pct is not None
            else ""
        )
    )
    if career.typical_education < models.Education.ASSOCIATE:
        st.success("This career doesn't typically need a college degree.", icon=":material/check:")
    st.markdown("**How people get into it**")
    for passage in store.passages_of(career.id, "how-to-become-one"):
        _render_passage(passage, store)
    st.markdown("**Related majors**")
    majors = store.majors_of(career.id)
    if majors:
        st.markdown("\n".join(f"- {_escape(m.title)}" for m in majors[:12]))
        if len(majors) > 12:
            st.caption(f"{len(majors) - 12} more are listed in the source.")
        source = store.sources["cip_soc"]
        st.caption(
            f"[{source.name}]({source.url}), {source.publisher}. Matched by description, not by what graduates "
            "went on to do."
        )
    else:
        st.markdown("None is listed in the sources.")


# ---------------------------------------------------------------- shared ----
def _render_credits(store) -> None:
    st.caption(f"Data copied {store.date}. " + " ".join(f"{s.credit}" for s in store.sources.values()))


def _passage_title(passage) -> str:
    return f"{passage.subject_title}: {passage.section.replace('-', ' ')}"


def _escape(text: str) -> str:
    """Stop Streamlit from reading dollar amounts as maths."""
    return text.replace("$", "\\$")
