# Holdout set (SYNTHETIC, unseen by Disconfirm's prompts)

These 4 interviews (`interviews/`) were written by a **different model**, the team's local open-weight `gpt-oss-20b`, using only the ShiftLoop idea and hypotheses (`eval/make_holdout.py`). It never saw Disconfirm's prompts or outputs. They aren't real people.

What it's used for:
- **Leading-question holdout.** Two blind labelling passes agreed on all 8 interviewer questions, so these labels are reliable. Scores are in `eval/results/README.md`.
- **Set B of the time study** (`submission/time-study/`).
- **Evidence holdout: pending.** The two model passes barely agreed on evidence labels (Jaccard 0.16), so we report no evidence score on this set until a human labels it (`LABELLING.md`).

Provenance and agreement numbers: `provenance.json`.
