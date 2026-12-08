"""Disconfirm: Streamlit UI. Run with:  streamlit run app.py"""
from __future__ import annotations

import html
import json
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from disconfirm.llm import LLM, PROVIDERS, LLMError, available_providers
from disconfirm.models import Hypothesis, Verdict
from disconfirm.pipeline import (
    add_founder_evidence,
    analyze,
    draft_hypotheses,
    effective_mappings,
    evidence_counts,
    load_transcript,
    next_interview_questions,
    has_interviewer_lines,
    override_count,
    relabel_interviewer,
)
from disconfirm.report import LABELS, decision_log

ROOT = Path(__file__).parent
SAMPLE = ROOT / "samples" / "shiftloop"
load_dotenv(ROOT / ".env")

st.set_page_config(page_title="Disconfirm", page_icon="🔎", layout="wide")
S = st.session_state
STEPS = ["1 · Hypotheses", "2 · Interviews", "3 · Evidence & verdicts", "4 · Decision log"]


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Instrument+Serif:ital@0;1&display=swap');
:root{--bg:#0B0B0F;--surface:#15151C;--border:#26262F;--text:#EDEDF2;--muted:#9A9AA8;--accent:#FF5A47;--green:#3DD68C;--ease:cubic-bezier(.2,.7,.2,1)}
html,body,[data-testid="stApp"]{font-family:'Inter',system-ui,sans-serif}
[data-testid="stApp"]{background:radial-gradient(1200px 520px at 50% -10%,rgba(255,90,71,.10),transparent 60%),var(--bg)}
[data-testid="stHeader"]{background:transparent}
h1,h2,h3{font-family:'Instrument Serif',Georgia,serif!important;font-weight:400!important;letter-spacing:-.01em}
[data-testid="stMain"] h2{font-size:2.5rem;line-height:1.1;font-style:italic}
[data-testid="stMain"] h3{font-size:1.7rem}
[data-testid="stCaptionContainer"],.stCaption{color:var(--muted)!important}
@keyframes fadeUp{from{opacity:0;transform:translateY(20px)}to{opacity:1;transform:none}}
@keyframes sheen{0%{background-position:0% 50%}100%{background-position:200% 50%}}
@keyframes pulseRing{0%,100%{box-shadow:0 0 0 0 rgba(255,90,71,.45)}50%{box-shadow:0 0 0 6px rgba(255,90,71,0)}}
[data-testid="stMain"] h2,[data-testid="stMain"] h3,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p,
[data-testid="stAlert"],[data-testid="stExpander"],[data-testid="stDataFrame"]{animation:fadeUp .6s var(--ease) both}
[data-testid="stMain"] h2{animation-delay:.02s}
/* stepper */
.dc-steps{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 1.2rem;padding:0 0 1.1rem;border-bottom:1px solid var(--border)}
.dc-step{display:flex;align-items:center;gap:10px;padding:8px 16px 8px 8px;border:1px solid var(--border);border-radius:999px;background:var(--surface);color:var(--muted);font-size:.9rem;animation:fadeUp .55s var(--ease) both;transition:border-color .25s,color .25s}
.dc-step:nth-child(2){animation-delay:.06s}.dc-step:nth-child(3){animation-delay:.12s}.dc-step:nth-child(4){animation-delay:.18s}
.dc-dot{width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font-size:.8rem;font-weight:600;background:#20202a;color:var(--muted)}
.dc-step.done{color:var(--text)}.dc-step.done .dc-dot{background:rgba(61,214,140,.16);color:var(--green)}
.dc-step.now{color:#fff;border-color:var(--accent);background:rgba(255,90,71,.10);font-weight:600}
.dc-step.now .dc-dot{background:var(--accent);color:#0B0B0F;animation:pulseRing 2.4s ease-in-out infinite}
/* metrics */
[data-testid="stMain"] [data-testid="stMetric"]{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:16px 18px;animation:fadeUp .7s var(--ease) both;transition:transform .3s var(--ease),border-color .3s,box-shadow .3s}
[data-testid="stMain"] [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{animation-delay:.08s}
[data-testid="stMain"] [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"]{animation-delay:.16s}
[data-testid="stMain"] [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"]{animation-delay:.24s}
[data-testid="stMetric"]:hover{transform:translateY(-3px);border-color:rgba(255,90,71,.5);box-shadow:0 8px 28px rgba(255,90,71,.10)}
[data-testid="stMetricValue"]{font-family:'Instrument Serif',Georgia,serif;font-size:2.6rem;line-height:1.1}
[data-testid="stMetricLabel"]{color:var(--muted)}
/* expanders */
[data-testid="stExpander"]{border:1px solid var(--border)!important;border-radius:14px!important;background:var(--surface);transition:transform .3s var(--ease),border-color .3s,box-shadow .3s}
[data-testid="stExpander"]:hover{border-color:rgba(255,90,71,.45)!important;box-shadow:0 8px 28px rgba(255,90,71,.08)}
[data-testid="stExpander"]:nth-of-type(2){animation-delay:.1s}
/* quote cards */
.q-card{position:relative;margin:.4rem 0 .3rem;padding:16px 20px 16px 22px;background:#0F0F15;border:1px solid var(--border);border-radius:12px;font-size:1.02rem;line-height:1.55;color:var(--text);animation:fadeUp .6s var(--ease) both;animation-delay:calc(var(--i,0)*70ms + .25s);transition:transform .3s var(--ease),border-color .3s,box-shadow .3s}
.q-card::before{content:"";position:absolute;left:0;top:10px;bottom:10px;width:4px;border-radius:4px;background:var(--muted)}
.q-card.contradicts::before{background:var(--accent)}.q-card.supports::before{background:var(--green)}
.q-card.contradicts:hover{transform:translateY(-3px);border-color:rgba(255,90,71,.6);box-shadow:0 10px 30px rgba(255,90,71,.15)}
.q-card.supports:hover{transform:translateY(-3px);border-color:rgba(61,214,140,.5);box-shadow:0 10px 30px rgba(61,214,140,.12)}
.q-card.irrelevant:hover{transform:translateY(-2px);border-color:#3a3a46}
.q-card .q-tag{display:block;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;font-weight:600;margin-bottom:6px;color:var(--muted)}
.q-card.contradicts .q-tag{color:var(--accent)}.q-card.supports .q-tag{color:var(--green)}
blockquote{border-left:4px solid var(--accent)!important;background:var(--surface);border-radius:0 10px 10px 0;padding:.6rem 1rem!important}
/* buttons */
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button{border-radius:10px;border:1px solid var(--border);transition:transform .25s var(--ease),border-color .25s,box-shadow .25s}
[data-testid="stButton"] button:hover,[data-testid="stDownloadButton"] button:hover{transform:translateY(-2px);border-color:rgba(255,90,71,.6)}
[data-testid="stButton"] button[kind="primary"]{border:0;color:#fff;font-weight:600;background:linear-gradient(110deg,#E8402F 0%,#FF5A47 30%,#FF8A6B 50%,#FF5A47 70%,#E8402F 100%);background-size:200% 100%;animation:sheen 4s linear infinite;box-shadow:0 6px 22px rgba(255,90,71,.28)}
[data-testid="stButton"] button[kind="primary"]:hover{box-shadow:0 10px 30px rgba(255,90,71,.4)}
[data-testid="stButton"] button[kind="primary"]:disabled{animation:none;opacity:.45;box-shadow:none}
[data-testid="stSidebar"]{background:var(--surface);border-right:1px solid var(--border)}
[data-testid="stSidebar"] [data-testid="stMetric"]{animation:none;padding:10px 12px}
[data-testid="stSidebar"] [data-testid="stMetricValue"]{font-size:1.8rem}
:focus-visible{outline:2px solid var(--accent)!important;outline-offset:2px}
@media (prefers-reduced-motion: reduce){
 *,*::before,*::after{animation:none!important;transition:none!important}
 [data-testid="stMetric"]:hover,.q-card:hover,[data-testid="stButton"] button:hover{transform:none!important}
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def init() -> None:
    defaults = {
        "step": 0, "idea": "", "customer": "", "hyps": [], "approved": False, "transcripts": [],
        "result": None, "overrides": {}, "verdicts": {}, "questions": [], "llm": None, "llm_sig": None,
        "sample": False, "t_analysis_done": None, "t_export": None, "predictions": {},
    }
    for k, v in defaults.items():
        S.setdefault(k, v)


def is_untouched_sample() -> bool:
    """True only if the loaded interviews and hypotheses are exactly the synthetic sample's."""
    p = json.loads((SAMPLE / "project.json").read_text())
    ts = sorted((SAMPLE / "interviews").glob("*.txt"))
    return ([t.text for t in S.transcripts] == [load_transcript(f.name, f.read_text()).text for f in ts]
            and [h.text for h in S.hyps] == [h["text"] for h in p["hypotheses"]])


def get_llm() -> LLM:
    model = S.get(f"model_{S.provider}")
    sig = (S.provider, model, bool(S.byo_key))
    if S.llm is None or S.llm_sig != sig:
        S.llm = LLM(S.provider, model or None, api_key=S.byo_key or None)
        S.llm_sig = sig
        S.llm.on_retry = st.toast
    # Only the untouched synthetic sample is cached to disk. Check the content, not just the flag:
    # the flag can be stale (e.g. uploads, then "Try the sample" again, leaves the uploads loaded).
    S.llm.use_cache = bool(S.sample) and is_untouched_sample()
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
    items = []
    for i, label in enumerate(STEPS):
        cls = "done" if i < S.step else ("now" if i == S.step else "")
        dot = "&#10003;" if i < S.step else str(i + 1)
        aria = ' aria-current="step"' if i == S.step else ""
        items.append(f'<div class="dc-step {cls}"{aria}><span class="dc-dot">{dot}</span>{html.escape(label.split("· ", 1)[1])}</div>')
    st.markdown('<div class="dc-steps">' + "".join(items) + "</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ step 1
def step_hypotheses() -> None:
    st.header("What do you believe about your customers?")
    st.write("Write hypotheses you could be **wrong** about. Disconfirm will look for evidence on both sides.")

    c1, c2 = st.columns([3, 1])
    with c2:
        if st.button("📂 Try the sample", help="Fictional startup 'ShiftLoop' with 5 synthetic interviews", width="stretch"):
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
                llm = get_llm()
                # Only the untouched sample idea may hit the disk cache; a founder's own idea never does.
                p = json.loads((SAMPLE / "project.json").read_text())
                llm.use_cache = bool(S.sample) and (S.idea, S.customer) == (p["idea"], p["customer"])
                S.hyps = draft_hypotheses(llm, S.idea, S.customer)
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
        S.result, S.overrides, S.verdicts, S.questions, S.predictions = None, {}, {}, [], {}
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
        if st.button("📂 Use sample interviews", width="stretch"):
            S.transcripts = [load_transcript(p.name, p.read_text()) for p in sorted((SAMPLE / "interviews").glob("*.txt"))]
            S.sample = True
            st.rerun()

    if S.transcripts:
        if S.sample:
            st.caption("🧪 Sample data: these interviews are **synthetic** and written by the Disconfirm team with Claude Code for the demo.")
        words = sum(len(t.text.split()) for t in S.transcripts)
        st.dataframe([{"Interview": t.name, "Lines": len(t.lines), "Words": len(t.text.split())} for t in S.transcripts],
                     width="stretch", hide_index=True)
        # Relabel first (the typed name is already in session state), so the warning below is never stale.
        n = 0
        if (S.get("my_names") or "").strip():
            relabelled = [relabel_interviewer(t, S.my_names.split(",")) for t in S.transcripts]
            n = sum(k for _, k in relabelled)
            if n:
                S.transcripts = [t for t, _ in relabelled]
                S.sample = False
        if not has_interviewer_lines(S.transcripts):
            st.warning("No `Interviewer:` lines found. If you asked the questions under your own name, type it below, "
                       "or your own words could be counted as customer evidence.")
        st.text_input("Your name as it appears in the transcripts (optional, comma-separated)", key="my_names",
                      placeholder="e.g. Ishaan, Akanksha",
                      help="Lines starting with these names (a first name also matches a full name, e.g. Ishaan → Ishaan Singh) "
                           "are treated as the interviewer's: never counted as "
                           "evidence, and checked for leading questions.", disabled=S.result is not None)
        if n:
            st.caption(f"✓ {n} line(s) relabelled as `Interviewer:`.")
        est_calls = len(S.transcripts) + len(S.hyps)
        st.caption(f"Estimated cost: about {est_calls} model calls and ~{int(words * 1.4 * 2 + est_calls * 900):,} tokens on a free tier.")
    else:
        st.info("No interviews yet. Upload files or use the sample.")

    st.subheader("Before you see the evidence: your gut call")
    st.caption("Optional. Write down what you believe now. The decision log will show whether the evidence changed your mind."
               + (" Locked: you have already seen the evidence." if S.result else ""))
    labels = list(LABELS)
    for h in S.hyps:
        pick = st.radio(f"**{h.id}** {h.text}", labels, index=labels.index(S.predictions[h.id]) if h.id in S.predictions else None,
                        horizontal=True, key=f"pred_{h.id}", format_func=LABELS.get, disabled=S.result is not None)
        if pick and S.result is None:
            S.predictions[h.id] = pick

    b1, b2 = st.columns([1, 5])
    b1.button("← Back", on_click=go, args=(0,))
    has_work = S.result is not None and bool(S.overrides or S.verdicts or
                                             any(m.source == "founder" for m in S.result.mappings))
    redo_ok = True
    if has_work:
        redo_ok = st.checkbox("Analyse again and discard my overrides, added evidence and verdicts", key="redo_ok")
    if b2.button("🔎 Analyse interviews", type="primary", disabled=not S.transcripts or not redo_ok):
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
    m3.metric("Quotes discarded", res.rejected_quotes, help="The model quoted something that is not in your transcripts (not even a near-exact match within one line), so it was dropped.")
    cached = res.seconds < 1 and S.llm is not None and S.llm.usage.cached_calls > 0
    m4.metric("Analysis time", "cached" if cached else f"{res.seconds:.0f}s",
              help="Answers replayed from the local cache: 0 new tokens." if cached else None)
    for e in res.errors:
        st.warning(f"Skipped: {e}. The rest of the analysis is still valid.")

    eff = effective_mappings(res, S.overrides)
    for h in S.hyps:
        s, c, people = evidence_counts(res, eff, h.id)
        verdict = S.verdicts.get(h.id)
        title = f"**{h.id}** {h.text}  ·  🔴 {c}  🟢 {s}" + (f"  ·  {LABELS[verdict.label]}" if verdict else "  ·  ⏳ awaiting your verdict")
        with st.expander(title, expanded=verdict is None or bool(S.get(f"add_on_{h.id}"))):
            if people < 3:
                st.warning(f"Thin evidence: only {people} interviewee(s) said anything relevant. Be careful about any verdict.")
            ms = [m for m in res.mappings if m.hypothesis_id == h.id]
            ms.sort(key=lambda m: S.overrides.get(f"{h.id}|{m.observation_id}", m.stance) != "contradicts")
            if not ms:
                st.caption("No evidence found for this hypothesis in these interviews.")
            for qi, m in enumerate(ms):
                o = res.observation(m.observation_id)
                if not o:
                    continue
                key = f"{h.id}|{m.observation_id}"
                q1, q2 = st.columns([4, 1.4])
                with q1:
                    stance_now = S.overrides.get(key, m.stance)
                    st.markdown(f'<div class="q-card {stance_now}" style="--i:{min(qi, 8)}"><span class="q-tag">{stance_now}</span>“{html.escape(o.quote)}”</div>',
                                unsafe_allow_html=True)
                    who = "added by you" if m.source == "founder" else f"agent: {stance_badge(m.stance)}. {m.rationale}"
                    st.caption(f"{nm.get(o.transcript_id, o.speaker)} · line {o.line_start} · {o.type.replace('_', ' ')}"
                               + (" · approximate match" if o.match == "fuzzy" else "")
                               + f" — {who}")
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

            if st.toggle("➕ Add evidence the agent missed", key=f"add_on_{h.id}"):
                a1, a2, a3 = st.columns([2, 1, 1.4])
                tmap = {t.name: t for t in S.transcripts}
                tname = a1.selectbox("Interview", list(tmap), key=f"add_t_{h.id}")
                t = tmap[tname]
                ln = a2.number_input("Line", min_value=1, max_value=max(len(t.lines), 1), step=1, key=f"add_l_{h.id}")
                stance = a3.radio("It", ["contradicts", "supports"], key=f"add_s_{h.id}", format_func=stance_badge)
                preview = t.lines[int(ln) - 1] if 0 < int(ln) <= len(t.lines) else ""
                st.caption(f"Line {int(ln)}: “{preview.strip()}”" if preview.strip() else f"Line {int(ln)} is empty.")
                if st.button("Add to the board", key=f"add_b_{h.id}"):
                    err = add_founder_evidence(res, t, int(ln), h.id, stance)
                    if err:
                        st.error(err)
                    else:
                        st.rerun()

            st.markdown("---")
            st.markdown("🧑‍⚖️ **Checkpoint 2: your verdict.** The agent has no vote.")
            if h.id in S.predictions:
                st.caption(f"Your gut call before seeing the evidence: {LABELS[S.predictions[h.id]]}")
            labels = list(LABELS)
            label = st.radio("Verdict", labels, index=labels.index(verdict.label) if verdict else None, horizontal=True,
                             key=f"vl_{h.id}", format_func=LABELS.get)
            why = st.text_area("Why? (required: what in the evidence convinced you)", value=verdict.rationale if verdict else "",
                               key=f"vr_{h.id}", height=80)
            mind = st.text_input("What would change your mind? (optional)", value=verdict.change_my_mind if verdict else "",
                                 key=f"vm_{h.id}")
            if st.button("Save verdict", key=f"vs_{h.id}"):
                if not label or len(why.split()) < 6:
                    st.error("Pick a verdict and explain it in a full sentence (at least 6 words): what in the evidence convinced you?")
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
    md = decision_log(S.idea or "My startup", S.hyps, res, eff, S.verdicts, names(), override_count(res, S.overrides), S.questions, stats, S.predictions)
    st.download_button("⬇️ Download decision log (Markdown)", md, file_name="decision-log.md", mime="text/markdown")
    st.markdown(md)
    st.button("← Back to evidence", on_click=go, args=(2,))


# ------------------------------------------------------------------ main
init()
inject_css()
sidebar()
stepper()
if S.step >= 1 and not S.approved:
    S.step = 0
if S.step >= 2 and S.result is None:
    S.step = 1
[step_hypotheses, step_interviews, step_board, step_log][S.step]()
