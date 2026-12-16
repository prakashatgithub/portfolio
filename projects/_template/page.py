"""Sample project: the minimal contract every project implements.

The shell renders the video (manifest ``youtube_url``), the idea (``idea.md``) and
the metrics (``metrics.json``) for you. Your code only has to provide::

    def render_demo(ctx: ProjectContext) -> None

``ctx`` gives you:
  ctx.complete(messages, system=..., max_tokens=...)  guarded Claude call (rate limits,
                                                       budgets, access-code accounting);
                                                       returns LLMResult or None
  ctx.settings                                         env-driven settings
  ctx.path                                             this project's folder (for data/assets)
  ctx.upload_limit_bytes()                             max upload size to accept

If ``uses_llm: true`` in the manifest, the shell shows the access-code gate before
calling ``render_demo``. Keep heavy imports inside functions so the site stays fast.
"""
from __future__ import annotations

import streamlit as st

KEYWORDS = {
    "Auto": ["car", "vehicle", "collision", "rear-ended", "windshield"],
    "Property": ["water", "roof", "fire", "flood", "burst pipe", "storm"],
    "Liability": ["slipped", "injured", "lawsuit", "third party"],
}


def keyword_triage(note: str) -> str:
    text = note.lower()
    scores = {k: sum(w in text for w in words) for k, words in KEYWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "Unclear"


def render_demo(ctx) -> None:
    note = st.text_area(
        "Claim note",
        "Customer reports a burst pipe in the upstairs bathroom; water came through the kitchen ceiling.",
        max_chars=ctx.settings.max_input_chars,
    )
    c1, c2 = st.columns(2)
    if c1.button("Keyword baseline (free)"):
        st.success(f"Line of business: **{keyword_triage(note)}**")
    if c2.button("Ask Claude", type="primary"):
        with st.spinner("Thinking…"):
            res = ctx.complete(
                [{"role": "user", "content": f"Claim note:\n{note}"}],
                system="You triage insurance claims. Reply with the line of business (Auto, Property, "
                       "Liability or Unclear) and one sentence of reasoning.",
                max_tokens=300,
            )
        if res:
            st.markdown(res.text)
            st.caption(f"{res.model} · {res.input_tokens + res.output_tokens} tokens · ~${res.cost_usd:.4f}")
