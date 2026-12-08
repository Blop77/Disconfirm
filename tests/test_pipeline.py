"""Pipeline tests with a scripted fake LLM: no network, no key, deterministic."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from disconfirm.llm import parse_json_object
from disconfirm.models import Hypothesis, Verdict
from disconfirm.pipeline import (
    analyze,
    chunk_lines,
    effective_mappings,
    evidence_counts,
    load_transcript,
    next_interview_questions,
    override_count,
)
from disconfirm.report import decision_log
from disconfirm.verify import locate_quote, question_is_leading, rule_based_leading

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples" / "shiftloop"


class FakeLLM:
    """Returns canned JSON per step prefix, and records the steps it was asked for."""

    def __init__(self, replies: dict[str, dict]):
        self.replies = replies
        self.steps: list[str] = []

    def json(self, system, user, step="", max_tokens=4096):
        self.steps.append(step)
        for prefix, reply in self.replies.items():
            if step.startswith(prefix):
                if isinstance(reply, Exception):
                    raise reply
                return reply
        return {}


def sample():
    hyps = [Hypothesis(**h) for h in json.loads((SAMPLE / "project.json").read_text())["hypotheses"]]
    ts = [load_transcript(p.name, p.read_text()) for p in sorted((SAMPLE / "interviews").glob("*.txt"))]
    return hyps, ts


# ----------------------------------------------------------------- verify
def test_exact_quote_is_located_with_real_line_numbers():
    _, ts = sample()
    marco = ts[0]
    found = locate_quote("I'd say about four hours a week", marco.lines)
    assert found and found[0] == 9 and found[3] == "exact"


def test_quote_with_smart_quotes_and_speaker_prefix_still_matches():
    _, ts = sample()
    found = locate_quote("Marco: Yesterday. Honestly, it’s every week.", ts[0].lines)
    assert found and found[0] == 4


def test_invented_quote_is_rejected():
    _, ts = sample()
    assert locate_quote("I would definitely pay 30 euros for this app tomorrow", ts[0].lines) is None


def test_fuzzy_match_tolerates_one_dropped_word():
    _, ts = sample()
    found = locate_quote("Nobody answered for two hours", ts[0].lines)  # exact
    assert found
    fuzzy = locate_quote("messages get lost in group, people say ok to something and then forget", ts[0].lines)
    assert fuzzy and fuzzy[3] == "fuzzy" and fuzzy[0] == 11


def test_rule_detector_flags_all_gold_leading_questions():
    _, ts = sample()
    gold = json.loads((SAMPLE / "gold.json").read_text())["leading_questions"]
    flagged = {(t.id, q) for t in ts for _, q, _, _ in rule_based_leading(t.lines)}
    for g in gold:
        assert any(t == g["transcript"] and g["anchor"].lower() in q.lower() for t, q in flagged), g


def test_open_questions_are_not_flagged():
    assert question_is_leading("Tell me about the last time a shift changed at the last minute.") is None
    assert question_is_leading("Would you pay for this?") is not None


# ----------------------------------------------------------------- pipeline
def test_analyze_drops_invented_and_interviewer_quotes_and_bad_mappings():
    hyps, ts = sample()
    replies = {
        "extract:01_marco_pizzeria": {
            "observations": [
                {"speaker": "Marco", "quote": "about four hours a week", "summary": "4h/week", "type": "pain"},
                {"speaker": "Marco", "quote": "30 euros is a lot when my margin is four percent", "summary": "price", "type": "willingness_to_pay"},
                {"speaker": "Marco", "quote": "I would happily pay 50 euros every month", "summary": "invented", "type": "willingness_to_pay"},
                {"speaker": "Interviewer", "quote": "Would you pay 30 euros a month for it?", "summary": "q", "type": "other"},
            ],
            "leading_questions": [{"question": "Wouldn't it be great if an app did all of that for you?", "problem": "leading", "rewrite": "x"},
                                  {"question": "Some question that does not exist in the text", "problem": "leading", "rewrite": "x"}],
        },
        "map:H1": {"mappings": [{"id": "01_marco_pizzeria#1", "stance": "supports", "rationale": "4h"},
                                {"id": "does-not-exist#9", "stance": "supports", "rationale": "ghost"}]},
        "map:H3": {"mappings": [{"id": "01_marco_pizzeria#2", "stance": "contradicts", "rationale": "margin"},
                                {"id": "01_marco_pizzeria#1", "stance": "maybe", "rationale": "bad label"}]},
    }
    res = analyze(FakeLLM(replies), hyps, ts[:1])
    assert [o.quote for o in res.observations] == ["about four hours a week", "30 euros is a lot when my margin is four percent"]
    assert res.rejected_quotes == 2
    assert all(o.speaker == "Marco" for o in res.observations)
    assert {(m.hypothesis_id, m.stance) for m in res.mappings} == {("H1", "supports"), ("H3", "contradicts")}
    lines = {q.line: q.source for q in res.leading_questions}
    assert lines[13] == "llm" and lines[15] == "rule"  # model flag kept, rule caught the one it missed
    assert len(lines) == 2


def test_one_failing_file_does_not_stop_the_run():
    hyps, ts = sample()
    from disconfirm.llm import LLMError
    res = analyze(FakeLLM({"extract:02": LLMError("rate limit")}), hyps, ts[:3])
    assert len(res.errors) == 1 and "rate limit" in res.errors[0]


def test_overrides_flip_and_remove_mappings():
    hyps, ts = sample()
    replies = {
        "extract:01": {"observations": [{"quote": "about four hours a week", "type": "pain"},
                                         {"quote": "Nobody answered for two hours", "type": "pain"}]},
        "map:H1": {"mappings": [{"id": "01_marco_pizzeria#1", "stance": "supports", "rationale": ""},
                                {"id": "01_marco_pizzeria#2", "stance": "supports", "rationale": ""}]},
    }
    res = analyze(FakeLLM(replies), hyps, ts[:1])
    ov = {"H1|01_marco_pizzeria#1": "contradicts", "H1|01_marco_pizzeria#2": "irrelevant"}
    eff = effective_mappings(res, ov)
    assert [(m.observation_id, m.stance) for m in eff] == [("01_marco_pizzeria#1", "contradicts")]
    assert override_count(res, ov) == 2
    assert evidence_counts(res, eff, "H1") == (0, 1, 1)


def test_next_questions_self_check_flags_leading_output():
    hyps, _ = sample()
    llm = FakeLLM({"next_interview": {"questions": [
        {"hypothesis_id": "H3", "question": "Would you pay 30 euros a month?", "why": "price"},
        {"hypothesis_id": "H1", "question": "Tell me about the last shift change you handled.", "why": "time"},
    ]}})
    qs = next_interview_questions(llm, hyps, {}, {})
    assert qs[0]["warning"] and not qs[1]["warning"]


def test_report_contains_founder_verdict_and_contradicting_first():
    hyps, ts = sample()
    replies = {"extract:01": {"observations": [{"quote": "30 euros is a lot when my margin is four percent", "type": "willingness_to_pay"}]},
               "map:H3": {"mappings": [{"id": "01_marco_pizzeria#1", "stance": "contradicts", "rationale": "price"}]}}
    res = analyze(FakeLLM(replies), hyps, ts[:1])
    v = {"H3": Verdict(hypothesis_id="H3", label="invalidated", rationale="Nobody said yes to 30 EUR without hedging.")}
    md = decision_log("ShiftLoop", hyps, res, res.mappings, v, {"01_marco_pizzeria": "Marco"}, 0, [], {"Model": "fake"})
    assert "Invalidated" in md and "Nobody said yes" in md
    h3 = md.split("## H3")[1]
    assert h3.index("Contradicting") < h3.index("Supporting")


def test_report_shows_gut_call_and_whether_evidence_changed_it():
    hyps, _ = sample()
    v = {h: Verdict(hypothesis_id=h, label="invalidated", rationale="Price objections everywhere.") for h in ("H1", "H3")}
    md = decision_log("ShiftLoop", hyps, analyze(FakeLLM({}), hyps, []), [], v, {}, 0, [], {},
                      predictions={"H1": "invalidated", "H3": "validated"})
    assert "changed the founder's mind on **1 of 2** hypotheses they called before seeing it (H3)." in md
    assert md.split("## H3")[1].index("Gut call") < md.split("## H3")[1].index("**Verdict:**")


# ----------------------------------------------------------------- misc
def test_chunking_keeps_all_lines():
    lines = [f"A: line {i} " + "x" * 50 for i in range(500)]
    chunks = chunk_lines(lines, max_chars=2000)
    assert len(chunks) > 1 and sum(len(c) for _, c in chunks) == 500
    assert chunks[1][0] == len(chunks[0][1]) + 1


def test_vtt_is_converted_to_speaker_lines():
    vtt = "WEBVTT\n\n1\n00:00:01.000 --> 00:00:03.000\n<v Interviewer>How do you plan?</v>\n\n2\n00:00:04.000 --> 00:00:06.000\n<v Ana>On paper.</v>\n"
    t = load_transcript("x.vtt", vtt)
    assert t.lines == ["Interviewer: How do you plan?", "Ana: On paper."]


@pytest.mark.parametrize("text", ['```json\n{"a": 1}\n```', 'Sure! {"a": 1} hope this helps', '{"a": 1}'])
def test_parse_json_object_tolerates_wrapping(text):
    assert parse_json_object(text) == {"a": 1}


def test_llm_retries_overloaded_provider_then_succeeds(monkeypatch, tmp_path):
    """Free tiers return 503 when overloaded; the client must back off and retry, not fail the run."""
    import httpx2 as httpx
    from types import SimpleNamespace
    from openai import InternalServerError
    from disconfirm import llm as llm_mod

    monkeypatch.setattr(llm_mod, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: None)
    client = llm_mod.LLM("ollama", use_cache=False)
    shown: list[str] = []
    client.on_retry = shown.append
    calls = {"n": 0}

    def create(**kw):
        calls["n"] += 1
        if calls["n"] == 1:
            req = httpx.Request("POST", "http://x")
            raise InternalServerError("overloaded", response=httpx.Response(503, request=req), body=None)
        msg = SimpleNamespace(content='{"ok": true}')
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=SimpleNamespace(prompt_tokens=3, completion_tokens=2))

    monkeypatch.setattr(client._client.chat.completions, "create", create)
    assert client.json("s", "u", step="t") == {"ok": True}
    assert calls["n"] == 2 and client.usage.retries == 1 and client.usage.total_tokens == 5
    assert shown and "Retrying" in shown[0]  # the founder sees why the app is waiting


@pytest.mark.parametrize("use_cache", [True, False])
def test_give_up_message_only_mentions_cache_when_caching(monkeypatch, tmp_path, use_cache):
    import httpx2 as httpx
    from openai import RateLimitError
    from disconfirm import llm as llm_mod
    from disconfirm.llm import LLMError

    monkeypatch.setattr(llm_mod, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: None)
    client = llm_mod.LLM("ollama", use_cache=use_cache)

    def create(**kw):
        req = httpx.Request("POST", "http://x")
        raise RateLimitError("slow down", response=httpx.Response(429, request=req), body=None)

    monkeypatch.setattr(client._client.chat.completions, "create", create)
    with pytest.raises(LLMError) as err:
        client.json("s", "u", step="t")
    assert "rate limit" in str(err.value)
    assert ("cached" in str(err.value)) is use_cache  # uploads aren't cached, so don't promise they are


def test_rate_limit_waits_as_long_as_the_provider_asks(monkeypatch, tmp_path):
    """Groq's free plan limits tokens per minute and says how long to wait; a fixed 4 s backoff gave up too early."""
    import httpx2 as httpx
    from types import SimpleNamespace
    from openai import RateLimitError
    from disconfirm import llm as llm_mod

    monkeypatch.setattr(llm_mod, "CACHE_DIR", tmp_path)
    slept: list[float] = []
    monkeypatch.setattr(llm_mod.time, "sleep", slept.append)
    client = llm_mod.LLM("ollama", use_cache=False)
    calls = {"n": 0}

    def create(**kw):
        calls["n"] += 1
        if calls["n"] <= 3:
            req = httpx.Request("POST", "http://x")
            raise RateLimitError("slow down", response=httpx.Response(429, request=req, headers={"retry-after": "21"}), body=None)
        msg = SimpleNamespace(content='{"ok": true}')
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1))

    monkeypatch.setattr(client._client.chat.completions, "create", create)
    assert client.json("s", "u", step="t") == {"ok": True}
    assert slept == [21.0, 21.0, 21.0]  # honoured the header, and 3 waits no longer exhaust the retries


def test_groq_asks_gpt_oss_for_low_reasoning_effort(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from disconfirm import llm as llm_mod

    monkeypatch.setattr(llm_mod, "CACHE_DIR", tmp_path)
    monkeypatch.setenv("GROQ_API_KEY", "test-not-a-real-key")
    client = llm_mod.LLM("groq", use_cache=False)
    seen = {}

    def create(**kw):
        seen.update(kw)
        msg = SimpleNamespace(content='{"ok": true}')
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1))

    monkeypatch.setattr(client._client.chat.completions, "create", create)
    client.json("s", "u", step="t")
    assert seen["model"] == "openai/gpt-oss-120b" and seen["extra_body"] == {"reasoning_effort": "low"}


def _res_with_marco():
    from disconfirm.models import AnalysisResult, Mapping, Observation, Transcript
    t = Transcript(id="m", name="Marco", text="Interviewer: Would you pay 30 euros?\nMarco: Maybe. I pay nothing for WhatsApp.\n"
                                            "Marco: We lose two hours a week on swaps.\n\nMarco: ok")
    o = Observation(id="m#1", transcript_id="m", speaker="Marco", quote="I pay nothing for WhatsApp.", summary="",
                    line_start=2, line_end=2)
    res = AnalysisResult(observations=[o], mappings=[Mapping(hypothesis_id="H3", observation_id="m#1", stance="contradicts", rationale="r")])
    return t, res


def test_founder_can_add_missed_evidence_but_not_interviewer_lines():
    from disconfirm.pipeline import add_founder_evidence, override_count
    t, res = _res_with_marco()
    assert add_founder_evidence(res, t, 3, "H1", "contradicts") is None
    added = res.mappings[-1]
    assert added.source == "founder" and res.observation(added.observation_id).quote == "We lose two hours a week on swaps."
    assert res.observation(added.observation_id).line_start == 3
    assert "interviewer" in add_founder_evidence(res, t, 1, "H1", "supports").lower()
    assert "no text" in add_founder_evidence(res, t, 4, "H1", "supports")
    assert "no text" in add_founder_evidence(res, t, 99, "H1", "supports")
    assert "already" in add_founder_evidence(res, t, 2, "H3", "supports")  # same line, same hypothesis
    assert add_founder_evidence(res, t, 2, "H2", "supports") is None  # existing quote, other hypothesis: reuse it
    assert res.mappings[-1].observation_id == "m#1"
    assert override_count(res, {}) == 0  # founder additions are not counted as overrides of the agent


def test_decision_log_counts_founder_additions():
    from disconfirm.models import Hypothesis
    from disconfirm.pipeline import add_founder_evidence
    from disconfirm.report import decision_log
    t, res = _res_with_marco()
    add_founder_evidence(res, t, 3, "H1", "contradicts")
    md = decision_log("X", [Hypothesis(id="H1", text="a"), Hypothesis(id="H3", text="b")], res, res.mappings, {},
                      {"m": "Marco"}, 0, [], {})
    assert "agent's 1 proposed evidence links, and added **1** piece(s)" in md
    assert "(added by the founder)" in md


def test_founder_name_is_relabelled_as_interviewer():
    from disconfirm.models import Transcript
    from disconfirm.pipeline import has_interviewer_lines, relabel_interviewer
    from disconfirm.verify import rule_based_leading
    t = Transcript(id="x", name="x", text="Ishaan: Would you pay 30 euros a month?\nMarco: Maybe.\nIshaan: Thanks")
    assert not has_interviewer_lines([t]) and rule_based_leading(t.lines) == []
    t2, n = relabel_interviewer(t, ["ishaan ", ""])
    assert n == 2 and t2.lines[1] == "Marco: Maybe." and len(t2.lines) == 3  # line numbers unchanged
    assert has_interviewer_lines([t2]) and rule_based_leading(t2.lines)[0][0] == 1
    assert relabel_interviewer(t, []) == (t, 0)


def test_founder_cannot_add_a_speaker_only_line():
    from disconfirm.models import AnalysisResult
    from disconfirm.pipeline import add_founder_evidence, load_transcript

    t = load_transcript("t.txt", "Dana: I use a sheet.\nDana:\n")
    res = AnalysisResult(observations=[], mappings=[])
    assert add_founder_evidence(res, t, 2, "H1", "supports") and not res.mappings
    assert add_founder_evidence(res, t, 1, "H1", "supports") is None


def test_first_name_matches_full_speaker_name():
    from disconfirm.models import Transcript
    from disconfirm.pipeline import relabel_interviewer
    t = Transcript(id="x", name="x", text="Ishaan Singh: Would you pay?\nMarco: No.\nIshaana: hi")
    t2, n = relabel_interviewer(t, ["Ishaan"])
    assert n == 1 and t2.lines[0].startswith("Interviewer:") and t2.lines[2] == "Ishaana: hi"


def test_near_copy_that_flips_a_negation_is_rejected():
    from disconfirm.verify import locate_quote
    lines = ["Interviewer: Would you pay?", "Marco: I would pay for it if it saved me two hours a week on swaps."]
    assert locate_quote("I would pay for it if it saved me two hours a week on swaps", lines)[3] == "exact"
    assert locate_quote("I would pay for it if it saved me two hours a weeek on swaps", lines)[3] == "fuzzy"  # typo: fine
    assert locate_quote("I wouldn't pay for it if it saved me two hours a week on swaps", lines) is None
    assert locate_quote("I would not pay for it if it saved me two hours a week on swaps", lines) is None
