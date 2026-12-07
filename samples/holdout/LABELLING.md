# Blind evidence labelling for the holdout (for a teammate who hasn't seen the prompts)

**Don't** look at `gold.json`, Disconfirm's output, or the prompts before you finish.

1. Read each file in `interviews/`. The hypotheses:
   - **H1:** owners spend 3+ hours/week on last-minute shift changes.
   - **H2:** coordinating swaps in group chats or texts is painful.
   - **H3:** owners would pay 30 EUR/month for a swap tool.
2. For every **interviewee** line that clearly bears on a hypothesis, add a row to `human_labels.csv`: `transcript,line,hypothesis,stance`.
   - `transcript` is the file name without `.txt`.
   - `line` is 1-based.
   - `stance` is `supports` or `contradicts`.
   - Partial support, a smaller number than claimed, "it works fine", already paying for something else, or someone else deciding all count as **contradicts**. Skip vague lines.
3. Time yourself and write the minutes at the bottom. It's useful context.
4. Tell Claude. The labels then become `gold.json` evidence and the holdout evidence score gets run.
