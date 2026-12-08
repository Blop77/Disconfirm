# Time-saved study: protocol (about 45 minutes per person)

This study produces the **measured** numbers for the Time-Saved Report (25% of the score). Run it with at least 3 people, ideally including someone outside the team. Report every person's result, including any where Disconfirm was not faster.

## Materials
- **Set A:** `samples/shiftloop/interviews/` (5 synthetic interviews).
- **Set B:** `samples/holdout/interviews/` (4 synthetic interviews, written by a different model, unseen by our prompts).
- **Set C (optional, recommended):** `samples/long/interviews/`, 3 long synthetic interviews (5,615 words). Use it to show whether the saving holds on long transcripts. It records **time only**: there are no reliable labels for contradicting recall, so leave those columns empty.
- **Hypotheses**, the same for both sets: see `samples/shiftloop/project.json` (H1 time, H2 chat pain, H3 pays 30 EUR).
- A timer (phone stopwatch) and `results.csv` from this folder.

## Counterbalancing
Each person does the manual method on one set and Disconfirm on the other. This means nobody uses the tool on interviews they've already read, and the order alternates between people.

| Person | First | Second |
|---|---|---|
| P1 | Manual on **A** | Disconfirm on **B** |
| P2 | Disconfirm on **A** | Manual on **B** |
| P3 | Manual on **B** | Disconfirm on **A** |
| P4 (optional) | Disconfirm on **B** | Manual on **A** |

## Steps for each person
1. **Before reading anything, record a gut call** (validated / invalidated / need more data) for H1, H2 and H3.
2. **Manual task:** start the timer. Read the set's interviews and, for each hypothesis, write down:
   - the quotes that support it;
   - the quotes that contradict it, with the interviewee's name and line number;
   - a verdict and a one-line reason.
   Stop the timer when all 3 verdicts are written.
3. **Disconfirm task:** start the timer when the app is open on step 1. Approve the hypotheses, load the set, analyse, review the board, override any wrong links, and save all 3 verdicts with reasons. Stop the timer at the decision log.
   - Use the live app on the Gemini free tier. **Don't use the replay demo for timed tasks:** it skips the model wait and the editing, so it would make the tool look faster.
   - The model's waiting time counts; it's part of the real cost.
4. **Write one row per task in `results.csv`:**
   - minutes;
   - how many of the set's *contradicting* labelled items the person cited. Count after the task, and don't look at the labels before. **Set A:** `samples/shiftloop/gold.json`. **Set B:** use only the human labels (`samples/holdout/human_labels.csv`, from `LABELLING.md`); the model-made evidence labels in its `gold.json` are unreliable. Until human labels exist, record the cited quotes and score them later.
   - the 3 verdicts;
   - whether any verdict differs from the gut call.

## Turn it into the report
```bash
.venv/bin/python tools/time_study.py submission/time-study/results.csv
```
This prints a Markdown table: each person's manual and tool times per interview, the median saving, contradicting-evidence recall for each method, and how many verdicts moved from the gut call. Paste it into `docs/SUBMISSION.md` and the Devpost Time-Saved Report, replacing the PENDING line.

## Honesty rules
- Report everyone, and keep slow results.
- Say who the testers were, for example "3 team members, 1 classmate". Note that team members know the tool.
- The interviews are synthetic and short, so real 45-minute transcripts would take longer. Say so, and don't extrapolate.
