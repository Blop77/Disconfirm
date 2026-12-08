# Time-saved study: protocol (about 45 minutes per person)

This study produces the **measured** numbers for the Time-Saved Report (25% of the score). Run it with at least 3 people, ideally including someone outside the team. Report every person's result, including any where Disconfirm was not faster.

## Materials
- **Set A:** `samples/shiftloop/interviews/` (5 synthetic interviews).
- **Set B:** `samples/holdout/interviews/` (4 synthetic interviews, written by a different model, unseen by our prompts).
- **Sets C and D (optional, recommended):** `samples/long/interviews/` (Set C, 5,615 words) and `samples/long_d/interviews/` (Set D, 5,229 words), 3 long synthetic interviews each, with different interviewees. They show whether the saving holds on long transcripts. Use them as a second counterbalanced pair: whoever did Set A by hand does C by hand and D with Disconfirm; the others do the reverse. They record **time only**: there are no reliable labels for contradicting recall, so leave those columns empty.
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

### What a row looks like
`results.csv` starts with only its header row: **each tester adds 2 rows**, one per task. The example below is illustrative only, not a result. Don't copy it into the file:

```
person,role,set,method,minutes,interviews,contradicting_cited,contradicting_gold,verdict_h1,verdict_h2,verdict_h3,gut_h1,gut_h2,gut_h3,notes
P1,classmate,A,manual,24.5,5,6,11,invalidated,validated,need_more_data,validated,validated,validated,
P1,classmate,B,disconfirm,11.0,4,,,invalidated,validated,invalidated,validated,validated,validated,Set B scored later from human labels
```
- `role`: `team`, `classmate`, or `founder`.
- `method`: `manual` or `disconfirm`. `minutes`: from the stopwatch, decimals allowed.
- `contradicting_cited` / `contradicting_gold`: fill them for Set A (gold has 11). Leave them empty for Set B until human labels exist, and for Sets C and D.
- Verdicts and gut calls: `validated`, `invalidated` or `need_more_data`.

## Turn it into the report
```bash
.venv/bin/python tools/time_study.py submission/time-study/results.csv
```
This prints a Markdown table: each person's manual and tool times per interview, the median saving, contradicting-evidence recall for each method, and how many verdicts moved from the gut call. Paste it into `docs/SUBMISSION.md` and the Devpost Time-Saved Report, replacing the PENDING line.

## Honesty rules
- Report everyone, and keep slow results.
- Say who the testers were, for example "3 team members, 1 classmate". Note that team members know the tool.
- The interviews are synthetic and short, so real 45-minute transcripts would take longer. Say so, and don't extrapolate.
