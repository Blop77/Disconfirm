"""Disconfirm: Streamlit UI. Run with:  streamlit run app.py"""
from __future__ import annotations

import json
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from disconfirm.llm import LLM, PROVIDERS, LLMError, available_providers
from disconfirm.models import Hypothesis, Verdict
from disconfirm.pipeline import (
    analyze,
    draft_hypotheses,
    effective_mappings,
    evidence_counts,
    load_transcript,
    next_interview_questions,
    override_count,
)
from disconfirm.report import LABELS, decision_log

ROOT = Path(__file__).parent
SAMPLE = ROOT / "samples" / "shiftloop"
load_dotenv(ROOT / ".env")

st.set_page_config(page_title="Disconfirm", page_icon="🔎", layout="wide")
S = st.session_state
STEPS = ["1 · Hypotheses", "2 · Interviews", "3 · Evidence & verdicts", "4 · Decision log"]


def init() -> None:
    defaults = {
        "step": 0, "idea": "", "customer": "", "hyps": [], "approved": False, "transcripts": [],
        "result": None, "overrides": {}, "verdicts": {}, "questions": [], "llm": None, "llm_sig": None,
        "sample": False, "t_analysis_done": None, "t_export": None,
    }
    for k, v in defaults.items():
        S.setdefault(k, v)


def get_llm() -> LLM:
    model = S.get(f"model_{S.provider}")
    sig = (S.provider, model, bool(S.byo_key))
    if S.llm is None or S.llm_sig != sig:
        S.llm = LLM(S.provider, model or None, api_key=S.byo_key or None)
        S.llm_sig = sig
    return S.llm


def names() -> dict[str, str]:
    return {t.id: t.name for t in S.transcripts}


def go(step: int) -> None:
    S.step = step


# ------------------------------------------------------------------ sidebar
def sidebar() -> None:
    with st.sidebar:
        st.markdown("### 🔎 Disconfirm")
        st.caption("Turns customer interviews into evidence for **and against** your hypotheses. You make every call.")
        ready = available_providers()
        opts = list(PROVIDERS)
        default = next((p for p in ("gemini", "groq", "ollama") if p in ready), "ollama")
        st.selectbox("Free model provider", opts, index=opts.index(default), key="provider",
                     format_func=lambda p: PROVIDERS[p]["label"] + ("" if p in ready else " (needs key)"))
        st.text_input("Model", value=PROVIDERS[S.provider]["model"], key=f"model_{S.provider}")  # per-provider key: switching provider must not keep another provider's model id
        if PROVIDERS[S.provider]["key_env"]:
            st.text_input("Your free API key (optional, kept only in this browser session)", type="password", key="byo_key",
                          help=f"Leave empty to use {PROVIDERS[S.provider]['key_env']} from the server's environment.")
        else:
            S.byo_key = ""
            st.caption("Runs on your own machine. Start Ollama and pull the model first.")
        if S.llm:
            u = S.llm.usage
            st.divider()
            st.markdown("**This session's AI usage**")
            c1, c2 = st.columns(2)
            c1.metric("LLM calls", u.calls, help=f"{u.cached_calls} more answered from local cache")
            c2.metric("Tokens", f"{u.total_tokens:,}")
            st.caption(f"Model time {u.seconds:.0f}s · retries {u.retries} · cached {u.cached_calls}")
        st.divider()
        if st.button("Start over", width="stretch"):
            for k in list(S.keys()):
                if k not in ("provider", "byo_key") and not k.startswith("model_"):
                    del S[k]
            st.rerun()


def stepper() -> None:
    cols = st.columns(len(STEPS))
    for i, (c, label) in enumerate(zip(cols, STEPS)):
        mark = "✅" if i < S.step else ("👉" if i == S.step else "⬜")
        c.markdown(f"{mark} **{label}**" if i == S.step else f"{mark} {label}")
    st.divider()


# ------------------------------------------------------------------ step 1
def step_hypotheses() -> None:
    st.header("What do you believe about your customers?")
    st.write("Write hypotheses you could be **wrong** about. Disconfirm will look for evidence on both sides.")

    c1, c2 = st.columns([3, 1])
    with c2:
        if st.button("📂 Load sample project", help="Fictional startup 'ShiftLoop' with 5 synthetic interviews", width="stretch"):
            p = json.loads((SAMPLE / "project.json").read_text())
            S.idea, S.customer = p["idea"], p["customer"]
            S.hyps = [Hypothesis(**h) for h in p["hypotheses"]]
            S.sample = True
            st.rerun()
    with c1:
        S.idea = st.text_input("Your idea in one sentence", value=S.idea, placeholder="An app that lets restaurant staff swap shifts…")
        S.customer = st.text_input("Who is the customer?", value=S.customer, placeholder="Owners of independent restaurants with 5–40 staff")

    if st.button("✨ Draft hypotheses for me", disabled=not (S.idea and S.customer)):
        with st.spinner("Drafting…"):
            try:
                S.hyps = draft_hypotheses(get_llm(), S.idea, S.customer)
                if not S.hyps:
                    st.warning("The model returned no hypotheses. Try again or write them yourself.")
            except LLMError as e:
                st.error(str(e))

    st.subheader("Your hypotheses")
    st.caption("Edit freely. These are yours, not the agent's. Add a number where you can (\"3+ hours per week\").")
    rows = st.data_editor(
        [{"Hypothesis": h.text} for h in S.hyps] or [{"Hypothesis": ""}],
        num_rows="dynamic", width="stretch", key=f"hyp_editor_{len(S.hyps)}_{S.sample}",
        column_config={"Hypothesis": st.column_config.TextColumn(width="large")},
    )
    texts = [r["Hypothesis"].strip() for r in rows if r.get("Hypothesis") and r["Hypothesis"].strip()]

    st.info("🧑‍⚖️ **Checkpoint 1.** Nothing is analysed until you approve these hypotheses.")
    if st.button("Approve hypotheses →", type="primary", disabled=not texts):
        S.hyps = [Hypothesis(id=f"H{i}", text=t) for i, t in enumerate(texts, 1)]
        S.approved = True
        S.result, S.overrides, S.verdicts, S.questions = None, {}, {}, []
        go(1)
        st.rerun()


# ------------------------------------------------------------------ step 2
def step_interviews() -> None:
    st.header("Add your interview notes or transcripts")
    st.write("Plain text, Markdown or `.vtt` subtitles. One line per utterance works best: `Name: what they said`. "
             "Mark your own lines as `Interviewer:` so Disconfirm can check your questions too.")
    with st.expander("Approved hypotheses", expanded=False):
        for h in S.hyps:
            st.markdown(f"**{h.id}** {h.text}")

    c1, c2 = st.columns([3, 1])
    with c1:
        files = st.file_uploader("Upload interviews", type=["txt", "md", "vtt"], accept_multiple_files=True)
        if files:
            loaded, seen = [], {}
            for f in files:
                t = load_transcript(f.name, f.getvalue())
                seen[t.id] = seen.get(t.id, 0) + 1
                if seen[t.id] > 1:  # same filename uploaded twice: keep ids unique
                    t = t.model_copy(update={"id": f"{t.id}_{seen[t.id]}", "name": f"{t.name} ({seen[t.id]})"})
                if len(t.text.split()) < 20:
                    st.warning(f"{f.name} has almost no text. It will add little evidence.")
                loaded.append(t)
            S.transcripts = loaded
            S.sample = False
    with c2:
        if st.button("📂 Use the 5 sample interviews", width="stretch"):
            S.transcripts = [load_transcript(p.name, p.read_text()) for p in sorted((SAMPLE / "interviews").glob("*.txt"))]
            S.sample = True
            st.rerun()

    if S.transcripts:
        if S.sample:
            st.caption("🧪 Sample data: these interviews are **synthetic** and written by the Disconfirm team for the demo.")
        words = sum(len(t.text.split()) for t in S.transcripts)
        st.dataframe([{"Interview": t.name, "Lines": len(t.lines), "Words": len(t.text.split())} for t in S.transcripts],
                     width="stretch", hide_index=True)
        est_calls = len(S.transcripts) + len(S.hyps)
        st.caption(f"Estimated cost: about {est_calls} model calls and ~{int(words * 1.4 * 2 + est_calls * 900):,} tokens on a free tier.")
    else:
        st.info("No interviews yet. Upload files or use the sample.")

    b1, b2 = st.columns([1, 5])
    b1.button("← Back", on_click=go, args=(0,))
    if b2.button("🔎 Analyse interviews", type="primary", disabled=not S.transcripts):
        bar = st.progress(0.0, text="Starting…")
        try:
            llm = get_llm()
            result = analyze(llm, S.hyps, S.transcripts, progress=lambda m, f: bar.progress(min(f, 1.0), text=m))
            if not result.observations and result.errors:
                bar.empty()
                st.error("Nothing could be analysed. " + result.errors[0].split(": ", 1)[-1])
                return
            S.result = result
            S.overrides, S.verdicts, S.questions = {}, {}, []
            S.t_analysis_done, S.t_export = time.time(), None
            go(2)
            st.rerun()
        except LLMError as e:
            st.error(str(e))


# ------------------------------------------------------------------ step 3
def stance_badge(s: str) -> str:
    return {"contradicts": "🔴 Contradicts", "supports": "🟢 Supports"}[s]


def step_board() -> None:
    res = S.result
    nm = names()
    st.header("Evidence board")
    st.write("Contradicting evidence is shown **first**. Check each quote, change what the agent got wrong, "
             "then give your verdict. The agent never gives one.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Verified quotes", len(res.observations))
    m2.metric("Proposed evidence links", len(res.mappings))
    m3.metric("Quotes discarded", res.rejected_quotes, help="The model quoted something that is not in your transcripts word-for-word, so it was dropped.")
    m4.metric("Analysis time", f"{res.seconds:.0f}s")
    for e in res.errors:
        st.warning(f"Skipped: {e}. The rest of the analysis is still valid.")

    eff = effective_mappings(res, S.overrides)
    for h in S.hyps:
        s, c, people = evidence_counts(res, eff, h.id)
        verdict = S.verdicts.get(h.id)
        title = f"**{h.id}** {h.text}  ·  🔴 {c}  🟢 {s}" + (f"  ·  {LABELS[verdict.label]}" if verdict else "  ·  ⏳ awaiting your verdict")
        with st.expander(title, expanded=verdict is None):
            if people < 3:
                st.warning(f"Thin evidence: only {people} interviewee(s) said anything relevant. Be careful about any verdict.")
            ms = [m for m in res.mappings if m.hypothesis_id == h.id]
            ms.sort(key=lambda m: S.overrides.get(f"{h.id}|{m.observation_id}", m.stance) != "contradicts")
            if not ms:
                st.caption("No evidence found for this hypothesis in these interviews.")
            for m in ms:
                o = res.observation(m.observation_id)
                if not o:
                    continue
                key = f"{h.id}|{m.observation_id}"
                q1, q2 = st.columns([4, 1.4])
                with q1:
                    st.markdown(f"> “{o.quote}”")
                    st.caption(f"{nm.get(o.transcript_id, o.speaker)} · line {o.line_start} · {o.type.replace('_', ' ')}"
                               + (" · approximate match" if o.match == "fuzzy" else "")
                               + f" — agent: {stance_badge(m.stance)}. {m.rationale}")
                with q2:
                    options = ["contradicts", "supports", "irrelevant"]
                    cur = S.overrides.get(key, m.stance)
                    choice = st.radio("Your call", options, index=options.index(cur), key=f"ov_{key}", horizontal=False,
                                      format_func=lambda x: {"contradicts": "🔴 Contradicts", "supports": "🟢 Supports", "irrelevant": "⚪ Not relevant"}[x],
                                      label_visibility="collapsed")
                    if choice != m.stance:
                        S.overrides[key] = choice
                    else:
                        S.overrides.pop(key, None)

            st.markdown("---")
            st.markdown("🧑‍⚖️ **Checkpoint 2: your verdict.** The agent has no vote.")
            labels = list(LABELS)
            label = st.radio("Verdict", labels, index=labels.index(verdict.label) if verdict else None, horizontal=True,
                             key=f"vl_{h.id}", format_func=LABELS.get)
            why = st.text_area("Why? (required: what in the evidence convinced you)", value=verdict.rationale if verdict else "",
                               key=f"vr_{h.id}", height=80)
            mind = st.text_input("What would change your mind? (optional)", value=verdict.change_my_mind if verdict else "",
                                 key=f"vm_{h.id}")
            if st.button("Save verdict", key=f"vs_{h.id}"):
                if not label or len(why.strip()) < 10:
                    st.error("Pick a verdict and explain it in at least a sentence.")
                else:
                    S.verdicts[h.id] = Verdict(hypothesis_id=h.id, label=label, rationale=why.strip(), change_my_mind=mind.strip())
                    st.rerun()

    if res.leading_questions:
        st.subheader(f"🎙️ Your interview technique: {len(res.leading_questions)} question(s) to rephrase")
        st.caption("Leading or hypothetical questions produce polite answers, not evidence. Weigh the answers to these less.")
        for q in res.leading_questions:
            st.markdown(f"- **{nm.get(q.transcript_id, q.transcript_id)}, line {q.line}** · _{q.problem}_: “{q.question}”  \n  ↳ {q.rewrite}")

    done = len(S.verdicts) == len(S.hyps)
    b1, b2 = st.columns([1, 5])
    b1.button("← Back", on_click=go, args=(1,))
    b2.button("Continue to decision log →", type="primary", disabled=not done, on_click=go, args=(3,),
              help=None if done else "Give a verdict on every hypothesis first.")
    if not done:
        st.caption(f"{len(S.verdicts)}/{len(S.hyps)} verdicts given.")


# ------------------------------------------------------------------ step 4
def step_log() -> None:
    res = S.result
    eff = effective_mappings(res, S.overrides)
    st.header("Decision log")
    counts = {h.id: evidence_counts(res, eff, h.id) for h in S.hyps}
    if not S.questions:
        if st.button("📝 Draft my next interview guide", type="primary"):
            with st.spinner("Writing questions about past behaviour…"):
                try:
                    S.questions = next_interview_questions(get_llm(), S.hyps, S.verdicts, counts)
                    st.rerun()
                except LLMError as e:
                    st.error(str(e))
    u = S.llm.usage if S.llm else None
    review_min = (time.time() - S.t_analysis_done) / 60 if S.t_analysis_done else 0
    stats = {
        "Model": f"{PROVIDERS[S.provider]['label']} / {S.llm.model if S.llm else '-'}",
        "LLM calls": f"{u.calls} (+{u.cached_calls} from cache)" if u else "-",
        "Tokens": f"{u.total_tokens:,}" if u else "-",
        "Agent analysis time": f"{res.seconds:.0f} s",
        "Elapsed time from analysis to this page (includes any idle time)": f"{review_min:.1f} min",
        "Interviews": str(len(S.transcripts)) + (" (synthetic sample)" if S.sample else ""),
    }
    md = decision_log(S.idea or "My startup", S.hyps, res, eff, S.verdicts, names(), override_count(res, S.overrides), S.questions, stats)
    st.download_button("⬇️ Download decision log (Markdown)", md, file_name="decision-log.md", mime="text/markdown")
    st.markdown(md)
    st.button("← Back to evidence", on_click=go, args=(2,))


# ------------------------------------------------------------------ main
init()
sidebar()
stepper()
if S.step >= 1 and not S.approved:
    S.step = 0
if S.step >= 2 and S.result is None:
    S.step = 1
[step_hypotheses, step_interviews, step_board, step_log][S.step]()
