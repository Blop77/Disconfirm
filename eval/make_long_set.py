"""Write Set C: long (~1,500-word) synthetic interviews for the time study, with the local open-weight model.

    python -m eval.make_long_set           # writes samples/long/{interviews/*.txt, project.json}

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
OUT = ROOT / "samples" / "long"
ASK = Path.home() / ".claude/skills/local-model/scripts/ask_local.py"
PROJECT = json.loads((ROOT / "samples/shiftloop/project.json").read_text())
HYPS = "\n".join(f'{h["id"]}: {h["text"]}' for h in PROJECT["hypotheses"])

PEOPLE = [
    ("10_Nadia_TapasBar", "Nadia, owner of a busy tapas bar with 14 staff, mostly students, two locations planned"),
    ("11_Paul_Brasserie", "Paul, general manager of a 35-staff brasserie owned by an investor group; owner signs off spending"),
    ("12_Ines_Crepe", "Ines, owner of a small creperie with 5 long-time staff and very stable schedules"),
]


def ask(prompt: str) -> dict:
    r = subprocess.run([sys.executable, str(ASK), prompt, "--json", "--effort", "medium", "--max-tokens", "9000",
                        "--temperature", "0.8"], capture_output=True, text=True, timeout=2400)
    if r.returncode:
        sys.exit(f"local model failed: {r.stderr[-800:]}")
    sys.stderr.write(r.stderr)
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", r.stdout.strip())
    return json.loads(t[t.find("{"): t.rfind("}") + 1])


def main():
    (OUT / "interviews").mkdir(parents=True, exist_ok=True)
    for iid, who in PEOPLE:
        d = ask(f"""Write a realistic, rambling customer-discovery interview transcript of about 1,400-1,800 words.
Startup idea being explored: {PROJECT['idea']}
Interviewee: {who}. The founder hopes to test these hypotheses (the interviewee doesn't know them):
{HYPS}
Format: one utterance per line, "Interviewer: ..." or "{who.split(',')[0]}: ...". 45-80 lines. Mostly the interviewee talks.
Make it natural: small talk, tangents (suppliers, hiring, rent), concrete past incidents with numbers (minutes, euros,
staff counts), the tools they really use, and evidence in BOTH directions for the hypotheses, buried in the conversation.
The interviewer asks mostly good open questions about past behaviour, plus one or two leading/hypothetical ones.
Synthetic: invent everything, no real businesses.
Reply as JSON: {{"lines": ["Interviewer: ...", "..."]}}""")
        lines = [l.strip() for l in d.get("lines", []) if isinstance(l, str) and ":" in l]
        (OUT / "interviews" / f"{iid}.txt").write_text("\n".join(lines) + "\n")
        print(iid, len(lines), "lines", sum(len(l.split()) for l in lines), "words", file=sys.stderr)
    (OUT / "project.json").write_text(json.dumps(PROJECT, indent=2))
    (OUT / "README.md").write_text("# Set C: long interviews (SYNTHETIC)\n\nWritten by the team's local open-weight "
                                   "gpt-oss-20b (`eval/make_long_set.py`), one call per interview, from the ShiftLoop idea and "
                                   "hypotheses only. Used as the long-transcript set of the time study. Labels: majority of 3 blind "
                                   "local-model passes (`eval/label_majority.py`); model labels, not human ground truth.\n")


if __name__ == "__main__":
    main()
