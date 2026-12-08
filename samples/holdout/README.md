# Holdout set (SYNTHETIC, unseen by Disconfirm's prompts)

These 4 interviews (`interviews/`) were written by a **different model**, the team's local open-weight `gpt-oss-20b`, using only the ShiftLoop idea and hypotheses (`eval/make_holdout.py`). It never saw Disconfirm's prompts or outputs. They aren't real people.

What it's used for:
- **Leading-question holdout.** Two blind labelling passes agreed on all 8 interviewer questions, so these labels are reliable. Scores are in `eval/results/README.md`.
- **Set B of the time study** (`submission/time-study/`).
- **Evidence holdout: pending.** The two model passes barely agreed on evidence labels (Jaccard 0.16), so we report no evidence score on this set until a human labels it (`LABELLING.md`).

Provenance and agreement numbers: `provenance.json` (2 passes) and `labelling-3pass.json` (3 passes).

**We also tried 3 blind passes with majority voting** (`eval/label_majority.py`, 2026-12-08), saved as `gold-3pass-majority.json`. Agreement stayed low: pairwise Jaccard 0.08–0.42, and only 1 of 15 majority labels was unanimous. Some majority labels are plainly wrong; for example *"The current system works…"* is marked as supporting "chat is painful". Our conclusion is that the local 20B model is not a reliable evidence annotator for this task, so evidence recall on the holdout waits for human labels. Leading-question labels were unanimous (8/8 in all 3 passes) and remain in use.
