"""Label a sample's interviews with N independent blind passes of the local model; keep majority labels.

    python -m eval.label_majority samples/holdout --passes 3

Each pass is a separate call to the user's local open-weight model (gpt-oss-20b via LM Studio) that sees only the
transcripts and the hypotheses: never Disconfirm's prompts, outputs or the other passes. A label (line, hypothesis,
stance) is kept if at least ceil(N/2)+... i.e. a strict majority of passes gave it. Writes <sample>/gold.json
(evidence + leading_questions) and <sample>/labelling.json (per-pass counts, agreement).

These are MODEL labels, not human ground truth. Report scores against them as "agreement with an independent model's
majority labels".
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASK = Path.home() / ".claude/skills/local-model/scripts/ask_local.py"


def ask(prompt: str, max_tokens=7000) -> dict:
    r = subprocess.run([sys.executable, str(ASK), prompt, "--json", "--effort", "high", "--max-tokens", str(max_tokens),
                        "--temperature", "0.6"], capture_output=True, text=True, timeout=2400)
    if r.returncode:
        sys.exit(f"local model failed: {r.stderr[-800:]}")
    sys.stderr.write(r.stderr)
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", r.stdout.strip())
    return json.loads(t[t.find("{"): t.rfind("}") + 1])


def prompt_for(hyps: str, files: list[tuple[str, list[str]]]) -> str:
    body = "\n\n".join(f"=== {iid} ===\n" + "\n".join(f"{n}: {l}" for n, l in enumerate(lines, 1)) for iid, lines in files)
    return f"""You are one of several independent annotators. Label customer-interview evidence carefully.
Hypotheses:
{hyps}

Rules:
- Only INTERVIEWEE lines (never lines starting "Interviewer:").
- Label a line only if it clearly gives evidence about the hypothesis: concrete time, money, tools, incidents, satisfaction.
  Merely naming a tool ("we use WhatsApp") is NOT evidence that it is painful.
- "supports" = the line makes the hypothesis more likely as stated. "contradicts" = the line makes it less likely: a
  smaller number than claimed, "it works fine", already paying for an alternative, someone else decides, a different
  problem matters more, hesitation about price.
- A line can bear on more than one hypothesis. Skip vague or irrelevant lines.
- Also list interviewer questions that are leading or hypothetical ("Wouldn't it be great...", "Would you pay...",
  "Would a ... be useful?", "Do you think our idea...", "How much do you hate...").

Interviews (line numbers on the left):
{body}

Reply as JSON: {{"labels": [{{"interview": "...", "line": 0, "hypothesis": "H1", "stance": "supports"}}],
 "leading": [{{"interview": "...", "line": 0}}]}}"""


def anchor(lines: list[str], n: int) -> str:
    text = lines[n - 1].split(":", 1)[-1].strip()
    words = text.split()
    for k in range(4, len(words) + 1):
        for s in range(0, len(words) - k + 1):
            cand = " ".join(words[s:s + k])
            if sum(cand.lower() in l.lower() for l in lines) == 1:
                return cand
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("--passes", type=int, default=3)
    a = ap.parse_args()
    sample = (ROOT / a.sample).resolve()
    project = json.loads((sample / "project.json").read_text())
    hyps = "\n".join(f'{h["id"]}: {h["text"]}' for h in project["hypotheses"])
    files = [(p.stem, p.read_text().splitlines()) for p in sorted((sample / "interviews").glob("*.txt"))]
    lines = dict(files)

    def valid(x):
        try:
            ln = lines[x["interview"]][int(x["line"]) - 1]
        except (KeyError, IndexError, ValueError, TypeError):
            return False
        return not ln.lower().startswith("interviewer:") and x.get("stance") in ("supports", "contradicts") \
            and x.get("hypothesis") in {h["id"] for h in project["hypotheses"]}

    passes_ev, passes_lq = [], []
    for i in range(a.passes):
        # long transcripts: label one interview per call so each call stays well inside the context window
        ev, lq = set(), set()
        chunks = [[f] for f in files] if sum(len(l) for _, l in files) > 120 else [files]
        for ch in chunks:
            out = ask(prompt_for(hyps, ch))
            ev |= {(x["interview"], int(x["line"]), x["hypothesis"], x["stance"]) for x in out.get("labels", []) if valid(x)}
            lq |= {(x["interview"], int(x["line"])) for x in out.get("leading", [])
                   if x.get("interview") in lines and str(x.get("line", "")).isdigit()
                   and 0 < int(x["line"]) <= len(lines[x["interview"]])
                   and lines[x["interview"]][int(x["line"]) - 1].lower().startswith("interviewer:")}
        passes_ev.append(ev); passes_lq.append(lq)
        print(f"pass {i + 1}: {len(ev)} evidence labels, {len(lq)} leading", file=sys.stderr)

    need = a.passes // 2 + 1
    ce, cl = Counter(itertools.chain.from_iterable(passes_ev)), Counter(itertools.chain.from_iterable(passes_lq))
    ev_major = sorted(k for k, c in ce.items() if c >= need)
    lq_major = sorted(k for k, c in cl.items() if c >= need)
    pair_j = [round(len(x & y) / max(len(x | y), 1), 3) for x, y in itertools.combinations(passes_ev, 2)]

    gold = {"_note": f"SYNTHETIC. MODEL labels (not human): majority of {a.passes} independent blind passes of a local "
                     "open-weight model (gpt-oss-20b) that never saw Disconfirm's prompts or outputs. Report scores as "
                     "agreement with these labels, not as ground truth.",
            "evidence": [{"transcript": i, "anchor": anchor(lines[i], n), "hypothesis": h, "stance": s} for i, n, h, s in ev_major],
            "leading_questions": [{"transcript": i, "anchor": anchor(lines[i], n)} for i, n in lq_major]}
    (sample / "gold.json").write_text(json.dumps(gold, indent=2))
    meta = {"labeller": "openai/gpt-oss-20b (LM Studio, local), independent blind passes", "passes": a.passes,
            "majority_threshold": need, "evidence_per_pass": [len(x) for x in passes_ev],
            "leading_per_pass": [len(x) for x in passes_lq], "evidence_majority": len(ev_major),
            "leading_majority": len(lq_major), "pairwise_jaccard_evidence": pair_j,
            "unanimous_evidence": sum(1 for c in ce.values() if c == a.passes)}
    (sample / "labelling.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
