"""End-to-end run of the Streamlit app with a fake model: both checkpoints, the gut call and the decision log."""
from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from disconfirm import llm as llm_mod

APP = str(Path(__file__).resolve().parents[1] / "app.py")
REPLIES = {
    "extract:01": {"observations": [{"quote": "30 euros is a lot when my margin is four percent", "type": "willingness_to_pay"}]},
    "map:H3": {"mappings": [{"id": "01_marco_pizzeria#1", "stance": "contradicts", "rationale": "price"}]},
}


class FakeClient:
    instances: list["FakeClient"] = []

    def __init__(self, provider, model=None, api_key=None, **_):
        self.provider, self.model, self.usage = provider, model or "fake", llm_mod.Usage()
        self.use_cache, self.on_retry = True, None
        FakeClient.instances.append(self)

    def json(self, system, user, step="", max_tokens=4096):
        return next((r for p, r in REPLIES.items() if step.startswith(p)), {})


def click(at: AppTest, label: str) -> AppTest:
    next(b for b in at.button if b.label.startswith(label)).click()
    return at.run()


def test_full_wizard_with_sample(monkeypatch):
    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    click(at, "📂 Use sample interviews")
    at.radio(key="pred_H3").set_value("validated").run()  # gut call: the founder expects people to pay
    click(at, "🔎 Analyse interviews")
    assert not at.exception and at.session_state["result"] is not None
    assert FakeClient.instances[-1].use_cache  # the synthetic sample may be cached

    for hid in ("H1", "H2", "H3"):
        at.radio(key=f"vl_{hid}").set_value("invalidated" if hid == "H3" else "need_more_data")
        at.text_area(key=f"vr_{hid}").input("Marco says 30 euros is a lot at a four percent margin.")
        at.button(key=f"vs_{hid}").click().run()
    assert len(at.session_state["verdicts"]) == 3
    click(at, "Continue to decision log")

    md = "\n".join(m.value for m in at.markdown)
    assert "Gut call before seeing evidence:** ✅ Validated" in md
    assert "changed the founder's mind on **1 of 1**" in md

    at.session_state["sample"] = False  # as if the founder had uploaded their own interviews
    click(at, "📝 Draft my next interview guide")
    assert FakeClient.instances[-1].use_cache is False  # real interviews never hit the disk cache

    click(at, "← Back to evidence")
    click(at, "← Back")
    assert at.radio(key="pred_H3").disabled  # the gut call can't be edited after seeing evidence


def test_drafting_a_real_idea_is_never_cached(monkeypatch):
    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "✨ Draft hypotheses for me")
    assert FakeClient.instances[-1].use_cache  # the untouched synthetic idea may be cached

    idea = next(t for t in at.text_input if t.label.startswith("Your idea"))
    idea.input("My real startup idea: a tool for dental clinics.").run()
    click(at, "✨ Draft hypotheses for me")
    assert FakeClient.instances[-1].use_cache is False  # a founder's own idea never hits the disk cache


def test_uploads_stay_uncached_after_clicking_try_the_sample(monkeypatch):
    from disconfirm.models import Transcript

    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    at.session_state["transcripts"] = [Transcript(id="own", name="own", text="Dana: private words about my clinic.")]
    at.session_state["sample"] = False  # as if the founder had uploaded their own interviews
    at.run()
    at.session_state["step"] = 0  # ...then went back and clicked "Try the sample" again: the flag is True, the uploads remain
    at.run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    assert at.session_state["sample"] and [t.id for t in at.session_state["transcripts"]] == ["own"]
    click(at, "🔎 Analyse interviews")
    assert FakeClient.instances[-1].use_cache is False  # stale flag must not send private interviews to the disk cache


# ---------------------------------------------------------------- checkpoint 2: founder-added evidence
def _to_board(monkeypatch):
    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    click(at, "📂 Use sample interviews")
    click(at, "🔎 Analyse interviews")
    assert not at.exception and at.session_state["result"] is not None
    return at


def _add(at, hid, tname, line, stance="supports"):
    at.toggle(key=f"add_on_{hid}").set_value(True).run()
    at.selectbox(key=f"add_t_{hid}").set_value(tname).run()
    at.number_input(key=f"add_l_{hid}").set_value(line).run()
    at.radio(key=f"add_s_{hid}").set_value(stance).run()
    at.button(key=f"add_b_{hid}").click().run()
    return at


def test_founder_can_add_evidence_and_it_reaches_the_log(monkeypatch):
    at = _to_board(monkeypatch)
    res = at.session_state["result"]
    t = at.session_state["transcripts"][0]
    line = next(i for i, l in enumerate(t.lines, 1) if l.startswith("Marco:") and i not in {o.line_start for o in res.observations})
    n0 = len(res.mappings)
    _add(at, "H1", t.name, line, "contradicts")
    assert not at.exception
    res = at.session_state["result"]
    assert len(res.mappings) == n0 + 1 and res.mappings[-1].source == "founder"
    assert not at.error
    # same line again: refused, nothing added
    _add(at, "H1", t.name, line, "supports")
    assert len(at.session_state["result"].mappings) == n0 + 1 and any("already on the board" in e.value for e in at.error)
    # interviewer line refused
    iline = next(i for i, l in enumerate(t.lines, 1) if l.startswith("Interviewer:"))
    _add(at, "H2", t.name, iline)
    assert any("interviewer" in e.value for e in at.error)
    assert len(at.session_state["result"].mappings) == n0 + 1
    # add then override to "Not relevant": drops out of counts and the log; not counted as an override
    obs_id = at.session_state["result"].mappings[-1].observation_id
    at.radio(key=f"ov_H1|{obs_id}").set_value("irrelevant").run()
    assert not at.exception and at.session_state["overrides"] == {f"H1|{obs_id}": "irrelevant"}
    for hid in ("H1", "H2", "H3"):
        at.radio(key=f"vl_{hid}").set_value("need_more_data")
        at.text_area(key=f"vr_{hid}").input("too few words")
        at.button(key=f"vs_{hid}").click().run()
    assert len(at.session_state["verdicts"]) == 0 and any("at least 6 words" in e.value for e in at.error)
    for hid in ("H1", "H2", "H3"):
        at.text_area(key=f"vr_{hid}").input("I need more interviews before deciding anything.")
        at.button(key=f"vs_{hid}").click().run()
    click(at, "Continue to decision log")
    md = "\n".join(m.value for m in at.markdown)
    assert "added **" not in md and "added by the founder" not in md and "changed or rejected **0**" in md
    # un-override: the addition reappears and is labelled
    click(at, "← Back to evidence")
    at.radio(key=f"ov_H1|{obs_id}").set_value("contradicts").run()
    click(at, "Continue to decision log")
    md = "\n".join(m.value for m in at.markdown)
    assert "added **1** piece(s) of evidence the agent missed" in md and "(added by the founder)" in md


def test_relabel_name_and_cache_off(monkeypatch):
    from disconfirm.models import Transcript

    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    at.session_state["transcripts"] = [Transcript(id="own", name="own", text="Dana: What do you do about shifts?\nSam: I use a sheet and it is a mess every week.")]
    at.session_state["sample"] = False
    at.run()
    assert any("No `Interviewer:` lines" in w.value for w in at.warning)
    at.text_input(key="my_names").input("  dana ").run()
    assert at.session_state["transcripts"][0].lines[0].startswith("Interviewer:")
    assert at.session_state["transcripts"][0].lines[1].startswith("Sam:")


def test_relabelling_the_sample_turns_cache_off(monkeypatch):
    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    click(at, "📂 Use sample interviews")
    at.text_input(key="my_names").input("Marco").run()
    assert not at.exception and not at.session_state["transcripts"][0].lines[1].startswith("Marco")
    click(at, "🔎 Analyse interviews")
    assert FakeClient.instances[-1].use_cache is False


def test_relabel_warning_disappears_in_the_same_run(monkeypatch):
    from disconfirm.models import Transcript

    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    at.session_state["transcripts"] = [Transcript(id="own", name="own", text="Dana: What do you do about shifts?\nSam: A sheet, it is a mess.")]
    at.session_state["sample"] = False
    at.run()
    assert any("No `Interviewer:` lines" in w.value for w in at.warning)
    at.text_input(key="my_names").input("DANA").run()
    assert not any("No `Interviewer:` lines" in w.value for w in at.warning)
    assert any("relabelled" in c.value for c in at.caption)


def test_reanalysing_needs_confirmation_once_the_founder_has_worked(monkeypatch):
    """'← Back' then 'Analyse' used to wipe overrides, added evidence and verdicts without asking."""
    monkeypatch.setattr(llm_mod, "LLM", FakeClient)
    at = AppTest.from_file(APP, default_timeout=30).run()
    click(at, "📂 Try the sample")
    click(at, "Approve hypotheses")
    click(at, "📂 Use sample interviews")
    click(at, "🔎 Analyse interviews")
    at.radio(key="vl_H3").set_value("invalidated")
    at.text_area(key="vr_H3").input("Marco says 30 euros is a lot at a four percent margin.")
    at.button(key="vs_H3").click().run()
    click(at, "← Back")
    analyse = next(b for b in at.button if b.label.startswith("🔎 Analyse interviews"))
    assert analyse.disabled  # protected until the founder ticks the box
    at.checkbox(key="redo_ok").check().run()
    assert not next(b for b in at.button if b.label.startswith("🔎 Analyse interviews")).disabled
    assert len(at.session_state["verdicts"]) == 1  # nothing discarded until they actually re-run
