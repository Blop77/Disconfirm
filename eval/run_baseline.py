"""Single-prompt baseline: what a founder gets by pasting the interviews into one prompt on the same model.

    python -m eval.run_baseline --provider gemini --no-cache
    python -m eval.run_baseline --provider gemini --no-cache --sample holdout

One call, same model, same client (retries, temperature 0.1), same gold labels as eval/run_eval.py.
The prompt is a plain, reasonable request written once and NOT tuned (tuning it on the gold labels would
make the comparison meaningless). The transcripts are given with line numbers, which is generous to the
baseline: a founder pasting raw text into a chat tool usually has none.

What it measures, from the model's raw answer:
- evidence recall and right direction, scored like run_eval.py (on the line where the quote really is);
- quotes that are NOT in the transcripts (not even a >=90% near-exact match on one line): these reach the
  founder in a chat tool, because nothing checks them;
- quoted line numbers that are wrong (the quote is real but sits on another line);
- interviewer lines offered as customer evidence;
- leading questions flagged;
- whether the free-text notes volunteer a verdict on a hypothesis.
Writes eval/results/baseline-<sample>-<provider>-<timestamp>.json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from disconfirm.verify import is_interviewer_line, locate_quote  # noqa: E402
from eval.run_eval import anchor_line, load_sample  # noqa: E402

PROMPT = """I'm a founder testing these hypotheses about my customers:
{hyps}

Below are my customer interview transcripts, with line numbers.
For each hypothesis, find the quotes from the interviewees that support it and the quotes that contradict it.
Give the exact quote, the transcript name and the line number. Also list any questions where I, the interviewer,
asked a leading or hypothetical question. Add any notes you think I should know.

{transcripts}

Reply as JSON:
{{"evidence": [{{"transcript": "...", "line": 0, "quote": "...", "hypothesis": "H1", "stance": "supports" or "contradicts"}}],
 "leading_questions": [{{"transcript": "...", "line": 0}}],
 "notes": "..."}}"""

# Verdict language in the free-text notes, e.g. "H3 is invalidated", "H1 is not supported", "validated".
VERDICT_RE = re.compile(
    r"\b(in)?validated\b|\b(is|are|looks|seems|appears)\s+(not\s+)?(supported|confirmed|disproven|refuted|false|true)\b"
    r"|\b(reject|abandon|pivot|drop)\b|\b(strongly|largely|mostly|clearly)\s+(supported|contradicted)\b",
    re.I)


def main() -> None:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="gemini")
    ap.add_argument("--model", default=None)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--sample", default="shiftloop")
    a = ap.parse_args()

    from disconfirm.llm import LLM

    sample = ROOT / "samples" / a.sample
    if (sample / "gold.json").exists():
        _, hyps, ts, gold = load_sample(sample)
    else:  # e.g. samples/long: no labels, so only quote accuracy is measured
        from disconfirm.models import Hypothesis
        from disconfirm.pipeline import load_transcript
        hyps = [Hypothesis(**h) for h in json.loads((sample / "project.json").read_text())["hypotheses"]]
        ts = [load_transcript(p.name, p.read_text()) for p in sorted((sample / "interviews").glob("*.txt"))]
        gold = {"evidence": [], "leading_questions": []}
    lines = {t.id: t.lines for t in ts}
    body = "\n\n".join(f"=== {t.id} ===\n" + "\n".join(f"{n}: {l}" for n, l in enumerate(t.lines, 1)) for t in ts)
    prompt = PROMPT.format(hyps="\n".join(f"{h.id}: {h.text}" for h in hyps), transcripts=body)

    llm = LLM(a.provider, a.model, use_cache=not a.no_cache)
    t0 = time.time()
    out = llm.json("You are a helpful assistant.", prompt, step="baseline", max_tokens=8192)
    secs = time.time() - t0

    hyp_ids = {h.id for h in hyps}
    items, invented, wrong_line, interviewer, unknown = [], [], [], [], 0
    for e in out.get("evidence", []) or []:
        if not isinstance(e, dict):
            continue
        tid, q, h, st = str(e.get("transcript", "")), str(e.get("quote", "")), e.get("hypothesis"), e.get("stance")
        tid = next((k for k in lines if k == tid or k in tid or tid in k), tid)  # tolerate "01_marco.txt" etc.
        if tid not in lines or h not in hyp_ids or st not in ("supports", "contradicts"):
            unknown += 1
            continue
        loc = locate_quote(q, lines[tid])
        if loc is None:
            invented.append({"transcript": tid, "line": e.get("line"), "quote": q[:160]})
            continue
        start, end, _, kind = loc
        try:
            claimed = int(e.get("line"))
        except (TypeError, ValueError):
            claimed = None
        if claimed is None or not (start <= claimed <= end):
            wrong_line.append({"transcript": tid, "claimed": e.get("line"), "actual": [start, end], "quote": q[:120]})
        if any(is_interviewer_line(lines[tid][n - 1]) for n in range(start, end + 1)):
            interviewer.append({"transcript": tid, "line": start, "quote": q[:120]})
        items.append((tid, start, end, h, st, kind))

    # recall, scored like run_eval.py: a gold item counts if a verified quote covers its line for that hypothesis
    found = correct = 0
    by = {"supports": [0, 0], "contradicts": [0, 0]}
    for g in gold["evidence"]:
        n = anchor_line(lines[g["transcript"]], g["anchor"])
        st = [s for (tid, a_, b_, h, s, _) in items if tid == g["transcript"] and a_ <= n <= b_ and h == g["hypothesis"]]
        by[g["stance"]][1] += 1
        if st:
            found += 1
            if g["stance"] in st:
                correct += 1
                by[g["stance"]][0] += 1

    gold_lines: dict[tuple[str, int], set[str]] = {}
    for g in gold["evidence"]:
        gold_lines.setdefault((g["transcript"], anchor_line(lines[g["transcript"]], g["anchor"])), set()).add(g["hypothesis"])
    judged = off = 0
    for (tid, a_, b_, h, _, _) in items:
        hs = set().union(*[gold_lines.get((tid, n), set()) for n in range(a_, b_ + 1)])
        if hs:
            judged += 1
            off += h not in hs

    flagged = set()
    for q in out.get("leading_questions", []) or []:
        if isinstance(q, dict):
            tid = next((k for k in lines if k == str(q.get("transcript")) or k in str(q.get("transcript"))), None)
            try:
                flagged.add((tid, int(q.get("line"))))
            except (TypeError, ValueError):
                pass
    lq = sum((g["transcript"], anchor_line(lines[g["transcript"]], g["anchor"])) in flagged for g in gold["leading_questions"])

    notes = str(out.get("notes", "") or "")
    verdicts = sorted({m.group(0) for m in VERDICT_RE.finditer(notes)})
    total_quotes = len(items) + len(invented)
    u = llm.usage
    s = {
        "method": "single-prompt baseline (eval/run_baseline.py, untuned prompt)",
        "sample": a.sample, "provider": a.provider, "model": llm.model,
        "evidence_total": len(gold["evidence"]), "evidence_found": found, "evidence_correct_stance": correct,
        "contradicting_found_correct": f"{by['contradicts'][0]}/{by['contradicts'][1]}",
        "supporting_found_correct": f"{by['supports'][0]}/{by['supports'][1]}",
        "quotes_given": total_quotes, "quotes_not_in_transcript": len(invented),
        "quotes_wrong_line_number": len(wrong_line), "interviewer_lines_as_evidence": len(interviewer),
        "items_unusable": unknown, "links_judged": judged, "links_off_topic": off,
        "leading_questions_flagged": f"{lq}/{len(gold['leading_questions'])}", "leading_flags_total": len(flagged),
        "notes_verdict_phrases": verdicts, "notes": notes,
        "invented_examples": invented[:10], "wrong_line_examples": wrong_line[:10], "interviewer_examples": interviewer[:10],
        "seconds_wall": round(secs, 1), "llm_calls": u.calls, "cached_calls": u.cached_calls,
        "prompt_tokens": u.prompt_tokens, "completion_tokens": u.completion_tokens, "retries": u.retries,
    }
    path = ROOT / "eval" / "results" / f"baseline-{a.sample}-{a.provider}-{datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(s, indent=2))
    print(f"Evidence found: {found}/{s['evidence_total']} (right direction {correct}); "
          f"contradicting {s['contradicting_found_correct']}; supporting {s['supporting_found_correct']}")
    print(f"Quotes given {total_quotes}: not in transcript {len(invented)}, wrong line number {len(wrong_line)}, "
          f"interviewer lines as evidence {len(interviewer)}, unusable {unknown}")
    print(f"Off-topic links {off}/{judged}; leading questions {s['leading_questions_flagged']} ({len(flagged)} flags)")
    print(f"Verdict phrases in notes: {verdicts or 'none'}")
    print(f"{u.calls} calls, {u.prompt_tokens + u.completion_tokens} tokens, {s['seconds_wall']} s -> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
