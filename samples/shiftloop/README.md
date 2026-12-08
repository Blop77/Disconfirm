# Sample project: ShiftLoop (SYNTHETIC)

Everything in this folder is **fictional**. It was written by the Disconfirm team, with Claude Code, to demo and evaluate the agent.
The people, businesses and quotes are invented. Any resemblance to real people is coincidental.

ShiftLoop is a made-up startup idea: an app that lets independent restaurants handle last-minute shift swaps.
The interviews deliberately contain evidence that **contradicts** the founder's hypotheses, plus a few
leading questions from the interviewer, so the demo shows the agent surfacing what a biased founder would miss.

- `project.json` - idea, target customer, hypotheses
- `interviews/*.txt` - 5 interview notes (one utterance per line, `Speaker: text`)
- `gold.json` - hand-written labels used by `eval/run_eval.py` (which evidence bears on which hypothesis, and which questions are leading)
