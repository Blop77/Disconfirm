"""Measure the agent against hand-written labels on the synthetic ShiftLoop interviews.

    python -m eval.run_eval --provider groq
    python -m eval.run_eval --rules-only        # no LLM: only the rule-based leading-question check

Writes eval/results/<provider>-<timestamp>.json and prints the headline numbers.
The gold labels are small (22 evidence items, 5 leading questions) and written by the team, so treat the
numbers as a sanity check, not a benchmark.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from disconfirm.models import Hypothesis  # noqa: E402
from disconfirm.pipeline import analyze, load_transcript  # noqa: E402
from disconfirm.verify import rule_based_leading  # noqa: E402

SAMPLE = ROOT / "samples" / "shiftloop"


def load_sample(sample: Path = SAMPLE):
    SAMPLE = sample
    project = json.loads((SAMPLE / "project.json").read_text())
    hyps = [Hypothesis(**h) for h in project["hypotheses"]]
    ts = [load_transcript(p.name, p.read_text()) for p in sorted((SAMPLE / "interviews").glob("*.txt"))]
    gold = json.loads((SAMPLE / "gold.json").read_text())
    return project, hyps, ts, gold


def anchor_line(lines: list[str], anchor: str) -> int:
    hits = [n for n, l in enumerate(lines, 1) if anchor.lower() in l.lower()]
    if len(hits) != 1:
        raise ValueError(f"anchor {anchor!r} matched {len(hits)} lines")
    return hits[0]


def score(res, ts, gold) -> dict:
    lines = {t.id: t.lines for t in ts}
    obs_by_line: dict[tuple[str, int], list[str]] = {}
    for o in res.observations:
        for n in range(o.line_start, o.line_end + 1):
            obs_by_line.setdefault((o.transcript_id, n), []).append(o.id)
    maps = {(m.hypothesis_id, m.observation_id): m.stance for m in res.mappings}

    found = correct = 0
    by_stance = {"supports": [0, 0], "contradicts": [0, 0]}  # [found with correct stance, total]
    misses = []
    for g in gold["evidence"]:
        n = anchor_line(lines[g["transcript"]], g["anchor"])
        stances = [maps[(g["hypothesis"], oid)] for oid in obs_by_line.get((g["transcript"], n), []) if (g["hypothesis"], oid) in maps]
        by_stance[g["stance"]][1] += 1
        if stances:
            found += 1
            if g["stance"] in stances:
                correct += 1
                by_stance[g["stance"]][0] += 1
            else:
                misses.append({**g, "got": stances})
        else:
            misses.append({**g, "got": "not found"})

    # Precision proxy: a link from an observation on a gold-labelled line to a hypothesis that line is NOT
    # labelled for is off-topic. (Links on unlabelled lines are not judged, so this is a lower bound on errors.)
    gold_by_line: dict[tuple[str, int], set[str]] = {}
    for g in gold["evidence"]:
        gold_by_line.setdefault((g["transcript"], anchor_line(lines[g["transcript"]], g["anchor"])), set()).add(g["hypothesis"])
    judged = off_topic = 0
    for m in res.mappings:
        o = res.observation(m.observation_id)
        hs = set().union(*[gold_by_line.get((o.transcript_id, n), set()) for n in range(o.line_start, o.line_end + 1)]) if o else set()
        if hs:
            judged += 1
            off_topic += m.hypothesis_id not in hs

    flagged = {(q.transcript_id, q.line) for q in res.leading_questions}
    lq_hits = sum((g["transcript"], anchor_line(lines[g["transcript"]], g["anchor"])) in flagged for g in gold["leading_questions"])
    total = len(gold["evidence"])
    return {
        "evidence_total": total,
        "evidence_found": found,
        "evidence_correct_stance": correct,
        "contradicting_found_correct": f"{by_stance['contradicts'][0]}/{by_stance['contradicts'][1]}",
        "supporting_found_correct": f"{by_stance['supports'][0]}/{by_stance['supports'][1]}",
        "leading_questions_flagged": f"{lq_hits}/{len(gold['leading_questions'])}",
        "leading_flags_total": len(res.leading_questions),
        "links_judged": judged,
        "links_off_topic": off_topic,
        "observations": len(res.observations),
        "mappings": len(res.mappings),
        "quotes_rejected_unverifiable": res.rejected_quotes,
        "errors": res.errors,
        "misses": misses,
    }


def main() -> None:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="groq")
    ap.add_argument("--model", default=None)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--rules-only", action="store_true")
    ap.add_argument("--sample", default="shiftloop", help="folder under samples/ (shiftloop = tuning set, holdout = unseen set)")
    a = ap.parse_args()

    _, hyps, ts, gold = load_sample(ROOT / "samples" / a.sample)
    if a.rules_only:
        lines = {t.id: t.lines for t in ts}
        flagged = {(t.id, n) for t in ts for n, *_ in rule_based_leading(t.lines)}
        hits = sum((g["transcript"], anchor_line(lines[g["transcript"]], g["anchor"])) in flagged for g in gold["leading_questions"])
        print(f"Rule-based leading-question detector: {hits}/{len(gold['leading_questions'])} gold questions flagged, "
              f"{len(flagged)} flags in total, 0 LLM calls.")
        return

    from disconfirm.llm import LLM

    llm = LLM(a.provider, a.model, use_cache=not a.no_cache)
    res = analyze(llm, hyps, ts, progress=lambda m, f: print(f"[{f:4.0%}] {m}", file=sys.stderr))
    s = score(res, ts, gold)
    u = llm.usage
    s.update({
        "provider": a.provider, "model": llm.model, "seconds_wall": round(res.seconds, 1),
        "llm_calls": u.calls, "cached_calls": u.cached_calls, "prompt_tokens": u.prompt_tokens,
        "completion_tokens": u.completion_tokens, "retries": u.retries,
    })
    tag = "" if a.sample == "shiftloop" else f"{a.sample}-"
    out = ROOT / "eval" / "results" / f"{tag}{a.provider}-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(s, indent=2))
    print(f"\nEvidence found: {s['evidence_found']}/{s['evidence_total']}  "
          f"(right direction: {s['evidence_correct_stance']})")
    print(f"Contradicting evidence surfaced correctly: {s['contradicting_found_correct']}")
    print(f"Supporting evidence surfaced correctly:    {s['supporting_found_correct']}")
    print(f"Off-topic links (on labelled lines): {s['links_off_topic']}/{s['links_judged']}  "
          f"(total links {s['mappings']} from {s['observations']} quotes)")
    print(f"Leading questions flagged: {s['leading_questions_flagged']}  (total flags {s['leading_flags_total']})")
    print(f"Unverifiable quotes discarded: {s['quotes_rejected_unverifiable']}")
    print(f"{u.calls} LLM calls ({u.cached_calls} cached), {u.prompt_tokens + u.completion_tokens} tokens, {s['seconds_wall']} s")
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
