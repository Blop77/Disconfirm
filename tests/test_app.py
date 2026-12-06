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
