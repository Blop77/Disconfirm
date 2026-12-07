"""Build a holdout set with a DIFFERENT model that never saw Disconfirm's prompts.

Three calls on the user's local open-weight model (gpt-oss-20b via LM Studio):
  1. author:      writes new interviews for the same ShiftLoop hypotheses (no labels)
  2. labeller A:  a fresh call, given only the transcripts and the hypotheses, labels them blind
  3. labeller B:  another independent blind call, same instructions
Gold labels = only the (line, hypothesis, stance) items both blind labellers agree on.
Leading-question gold = only the interviewer lines both labellers flag.

    python -m eval.make_holdout            # writes samples/holdout/{interviews/*.txt, gold.json, project.json, provenance.json}

The interviews are synthetic and labelled as such. Nothing here is tuned on Disconfirm's outputs.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "samples" / "holdout"
ASK = Path.home() / ".claude/skills/local-model/scripts/ask_local.py"
PROJECT = json.loads((ROOT / "samples/shiftloop/project.json").read_text())
HYPS = "\n".join(f'{h["id"]}: {h["text"]}' for h in PROJECT["hypotheses"])


def ask(prompt: str, max_tokens=9000) -> dict:
    r = subprocess.run([sys.executable, str(ASK), prompt, "--json", "--effort", "high", "--max-tokens", str(max_tokens),
                        "--temperature", "0.7"], capture_output=True, text=True, timeout=1800)
    if r.returncode:
        sys.exit(f"local model failed: {r.stderr[-800:]}")
    sys.stderr.write(r.stderr)
    text = r.stdout.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


AUTHOR = f"""You write realistic, messy customer-discovery interview notes for a startup idea, for testing an analysis tool.
Startup idea: {PROJECT['idea']}
Customer: {PROJECT['customer']}
The founder's hypotheses:
{HYPS}

Write 4 NEW interviews with different people (e.g. a food-truck owner, a hotel restaurant manager, a franchise owner, a
coffee-chain shift lead; invent first names only). Each interview: 14-20 lines, one utterance per line, format
"Speaker: text", the founder's lines start with "Interviewer:". Make the evidence MIXED and realistic: some lines support a
hypothesis, some contradict it (smaller numbers, "it works fine", already paying for something, someone else decides,
a different problem matters more), some are irrelevant chit-chat. Include 1-2 leading/hypothetical questions from the
interviewer in total across the 4 interviews (e.g. "Wouldn't it be great if...", "Would you pay X?"). Do not write any
evidence that is ambiguous on purpose to trick; keep it natural.

Make sure each interview has at least 3 interviewee lines with concrete facts (times, money, tools, incidents) that bear
on the hypotheses, in both directions across the set.

Reply as JSON:
{{"interviews": [{{"id": "06_<firstname>_<business>", "lines": ["Interviewer: ...", "Name: ..."]}}]}}
Use ids 06_..., 07_..., 08_..., 09_..."""


def labeller_prompt(interviews: list[dict]) -> str:
    body = "\n\n".join(f"=== {iv['id']} ===\n" + "\n".join(f"{n}: {l}" for n, l in enumerate(iv["lines"], 1)) for iv in interviews)
    return f"""You are an independent annotator. Read these customer interviews (synthetic) and label the evidence.
Hypotheses:
{HYPS}

For every INTERVIEWEE line (never the interviewer's) that clearly supports or contradicts a hypothesis, output its
interview id, line number, hypothesis id and stance. A line can bear on more than one hypothesis. Partial support, a
smaller number than claimed, "it works fine", already paying for an alternative, or someone else deciding counts as
"contradicts". Skip lines that are irrelevant or too vague to call. Also list the interviewer questions that are leading
or hypothetical ("Wouldn't it be...", "Would you pay...", "Do you think our idea...", "How much do you hate...").

Interviews (line numbers on the left):
{body}

Reply as JSON: {{"labels": [{{"interview": "...", "line": 0, "hypothesis": "H1", "stance": "supports"}}],
 "leading": [{{"interview": "...", "line": 0}}]}}"""


def main():
    author = ask(AUTHOR)
    ivs = [iv for iv in author.get("interviews", []) if iv.get("id") and len(iv.get("lines", [])) >= 6]
    if len(ivs) < 3:
        sys.exit(f"author pass produced {len(ivs)} usable interviews")
    a = ask(labeller_prompt(ivs), max_tokens=6000)
    b = ask(labeller_prompt(ivs), max_tokens=6000)

    key = lambda x: (x["interview"], int(x["line"]), x["hypothesis"], x["stance"])
    lines = {iv["id"]: iv["lines"] for iv in ivs}
    def ok(x):
        try:
            ln = lines[x["interview"]][int(x["line"]) - 1]
        except (KeyError, IndexError, ValueError, TypeError):
            return False
        return not ln.lower().startswith("interviewer:") and x.get("stance") in ("supports", "contradicts")
    A = {key(x) for x in a.get("labels", []) if ok(x)}
    B = {key(x) for x in b.get("labels", []) if ok(x)}
    agreed = sorted(A & B)
    la = {(x["interview"], int(x["line"])) for x in a.get("leading", []) if x.get("interview") in lines}
    lb = {(x["interview"], int(x["line"])) for x in b.get("leading", []) if x.get("interview") in lines}
    lead = sorted(la & lb)

    def anchor(iid, n):
        """Shortest unique substring of the line's text (after the speaker) to locate it later."""
        text = lines[iid][n - 1].split(":", 1)[-1].strip()
        words = text.split()
        for k in range(4, len(words) + 1):
            for s in range(0, len(words) - k + 1):
                cand = " ".join(words[s:s + k])
                if sum(cand.lower() in l.lower() for l in lines[iid]) == 1:
                    return cand
        return text

    OUT.joinpath("interviews").mkdir(parents=True, exist_ok=True)
    for iv in ivs:
        (OUT / "interviews" / f"{iv['id']}.txt").write_text("\n".join(iv["lines"]) + "\n")
    gold = {"_note": "SYNTHETIC holdout. Interviews written by a local open-weight model (gpt-oss-20b) that never saw "
                     "Disconfirm's prompts; labels kept only where two independent blind labelling passes agreed.",
            "evidence": [{"transcript": i, "anchor": anchor(i, n), "hypothesis": h, "stance": s} for i, n, h, s in agreed],
            "leading_questions": [{"transcript": i, "anchor": anchor(i, n)} for i, n in lead]}
    (OUT / "gold.json").write_text(json.dumps(gold, indent=2))
    (OUT / "project.json").write_text(json.dumps(PROJECT, indent=2))
    (OUT / "provenance.json").write_text(json.dumps({
        "author_model": "openai/gpt-oss-20b (LM Studio, local), interviews only",
        "labellers": "same model, two separate blind calls, never shown Disconfirm's prompts or outputs",
        "labeller_a_labels": len(A), "labeller_b_labels": len(B), "agreed_labels": len(agreed),
        "agreement_jaccard": round(len(agreed) / max(len(A | B), 1), 3),
        "leading_a": len(la), "leading_b": len(lb), "leading_agreed": len(lead)}, indent=2))
    print(json.dumps(json.loads((OUT / "provenance.json").read_text()), indent=1))


if __name__ == "__main__":
    main()
