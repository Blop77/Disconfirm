"""Write Set C: long (~1,500-word) synthetic interviews for the time study, with the local open-weight model.

    python -m eval.make_long_set           # Set C: writes samples/long/{interviews/*.txt, project.json}
    python -m eval.make_long_set --set D   # Set D: samples/long_d/, three different interviewees (for counterbalancing)

Each interview is a separate call to gpt-oss-20b (LM Studio, local) that sees only the ShiftLoop idea and hypotheses.
Long transcripts show whether the time saving holds beyond short notes. Label them afterwards with
`python -m eval.label_majority samples/long --passes 3`. All content is synthetic.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import argparse
ASK = Path.home() / ".claude/skills/local-model/scripts/ask_local.py"
PROJECT = json.loads((ROOT / "samples/shiftloop/project.json").read_text())
HYPS = "\n".join(f'{h["id"]}: {h["text"]}' for h in PROJECT["hypotheses"])

PEOPLE_D = [
    ("13_Omar_Burger", "Omar, owner of a burger joint with 11 staff, high turnover, uses a paid scheduling app he half likes"),
    ("14_Claire_Bistro", "Claire, co-owner of a 20-staff bistro; her partner does the rota; she handles payroll"),
    ("15_Yusuf_Bakery", "Yusuf, runs two bakeries with 9 staff, early shifts, family members fill most gaps"),
]

PEOPLE = [
    ("10_Nadia_TapasBar", "Nadia, owner of a busy tapas bar with 14 staff, mostly students, two locations planned"),
    ("11_Paul_Brasserie", "Paul, general manager of a 35-staff brasserie owned by an investor group; owner signs off spending"),
    ("12_Ines_Crepe", "Ines, owner of a small creperie with 5 long-time staff and very stable schedules"),
]


def ask(prompt: str) -> dict:
    """Plain text, one utterance per line: JSON broke on the quote marks people use when they talk."""
    r = subprocess.run([sys.executable, str(ASK), prompt, "--effort", "medium", "--max-tokens", "9000",
                        "--temperature", "0.8"], capture_output=True, text=True, timeout=2400)
    if r.returncode:
        sys.exit(f"local model failed: {r.stderr[-800:]}")
    sys.stderr.write(r.stderr)
    t = re.sub(r"^```\w*\s*|\s*```$", "", r.stdout.strip())
    return {"lines": [l.strip().strip("*").strip() for l in t.splitlines() if l.strip()]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="C", choices=["C", "D"])
    a = ap.parse_args()
    OUT = ROOT / "samples" / ("long" if a.set == "C" else "long_d")
    people = PEOPLE if a.set == "C" else PEOPLE_D
    (OUT / "interviews").mkdir(parents=True, exist_ok=True)
    for iid, who in people:
        d = ask(f"""Write a realistic, rambling customer-discovery interview transcript of about 1,400-1,800 words.
Startup idea being explored: {PROJECT['idea']}
Interviewee: {who}. The founder hopes to test these hypotheses (the interviewee doesn't know them):
{HYPS}
Format: one utterance per line, "Interviewer: ..." or "{who.split(',')[0]}: ...". 45-80 lines. Mostly the interviewee talks.
Make it natural: small talk, tangents (suppliers, hiring, rent), concrete past incidents with numbers (minutes, euros,
staff counts), the tools they really use, and evidence in BOTH directions for the hypotheses, buried in the conversation.
The interviewer asks mostly good open questions about past behaviour, plus one or two leading/hypothetical ones.
Synthetic: invent everything, no real businesses.
Reply with only the transcript: one utterance per line, nothing before or after it.""")
        lines = [l.strip() for l in d.get("lines", []) if isinstance(l, str) and ":" in l]
        (OUT / "interviews" / f"{iid}.txt").write_text("\n".join(lines) + "\n")
        print(iid, len(lines), "lines", sum(len(l.split()) for l in lines), "words", file=sys.stderr)
    (OUT / "project.json").write_text(json.dumps(PROJECT, indent=2))
    (OUT / "README.md").write_text(f"# Set {a.set}: long interviews (SYNTHETIC)\n\nWritten by the team's local open-weight "
                                   "gpt-oss-20b (`eval/make_long_set.py`), one call per interview, from the ShiftLoop idea and "
                                   "hypotheses only. Used as the long-transcript set of the time study. No evidence labels: the 3-pass "
                                   "model labelling tried on the holdout was too noisy to trust, so this set measures time and "
                                   "quote accuracy only.\n")


if __name__ == "__main__":
    main()
