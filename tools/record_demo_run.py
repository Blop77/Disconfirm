"""Record one real, uncached run of Disconfirm on the synthetic sample, for the in-browser replay demo.

    .venv/bin/python tools/record_demo_run.py            # writes site/demo/run.json

The replay page shows exactly this run (quotes, links, leading-question flags, counts); no AI runs in the browser.
The next-interview guide is recorded for the example verdicts listed in the file (it depends on verdicts).
"""
from __future__ import annotations

import json
import sys
import time
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from disconfirm.llm import LLM  # noqa: E402
from disconfirm.models import Hypothesis, Verdict  # noqa: E402
from disconfirm.pipeline import analyze, evidence_counts, load_transcript, next_interview_questions  # noqa: E402

SAMPLE = ROOT / "samples" / "shiftloop"
project = json.loads((SAMPLE / "project.json").read_text())
hyps = [Hypothesis(**h) for h in project["hypotheses"]]
ts = [load_transcript(p.name, p.read_text()) for p in sorted((SAMPLE / "interviews").glob("*.txt"))]

llm = LLM("gemini", use_cache=False)
t0 = time.time()
res = analyze(llm, hyps, ts)
example_verdicts = {"H1": "need_more_data", "H2": "validated", "H3": "invalidated"}
counts = {h.id: evidence_counts(res, res.mappings, h.id) for h in hyps}
verdicts = {k: Verdict(hypothesis_id=k, label=v, rationale="example") for k, v in example_verdicts.items()}
guide = next_interview_questions(llm, hyps, verdicts, counts)
u = llm.usage

out = {
    "recorded": {"date": str(date.today()), "provider": "Google Gemini API, free tier", "model": llm.model,
                 "uncached": True, "llm_calls": u.calls, "prompt_tokens": u.prompt_tokens,
                 "completion_tokens": u.completion_tokens, "analysis_seconds": round(res.seconds, 1),
                 "total_seconds": round(time.time() - t0, 1), "retries": u.retries},
    "project": project,
    "transcripts": [{"id": t.id, "name": t.name, "lines": t.lines} for t in ts],
    "observations": [o.model_dump() for o in res.observations],
    "mappings": [m.model_dump() for m in res.mappings],
    "leading_questions": [q.model_dump() for q in res.leading_questions],
    "rejected_quotes": res.rejected_quotes,
    "errors": res.errors,
    "guide": {"for_example_verdicts": example_verdicts, "questions": guide},
}
dst = ROOT / "site" / "demo" / "run.json"
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps(out["recorded"], indent=1))
print("observations", len(res.observations), "| mappings", len(res.mappings), "| leading", len(res.leading_questions),
      "| rejected", res.rejected_quotes, "| errors", res.errors, "| guide questions", len(guide))
