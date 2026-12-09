## Inspiration

Founders interview customers to test their assumptions, then re-read the notes and remember the quotes that agree with them. A generic AI summary can make this worse: it smooths over the objections and suggests what to do.

We wanted an agent that does the slow part, finding and sorting quotes, shows the evidence **against** the founder first, and leaves every decision to the founder.

## What it does

**The user:** a first-time founder with 5 interview transcripts and 3 beliefs about their customers, deciding whether to keep going.

1. **Checkpoint 1.** The founder writes hypotheses (or asks the agent to draft them). Nothing runs until they approve.
2. **Gut call (optional).** A verdict per hypothesis *before* any evidence. It locks when analysis starts.
3. **Verified evidence.** The agent extracts quotes. **Code checks each one against the transcript** and computes its line number: an exact match, or a near-exact match (≥90% similar) within one line, shown as "approximate". Anything else is dropped and counted.
4. **Evidence board.** Contradicting quotes first, then supporting. The founder's own leading questions ("Would you pay 30 euros a month?") are flagged with a rewrite.
5. **Checkpoint 2.** The founder flips or rejects any link, **adds any line the agent missed** (code refuses the interviewer's own lines), picks a verdict and **must write why** in a full sentence. The agent never proposes a verdict.
6. **Output.** A Markdown decision log (verdicts, reasons, quotes, overrides, whether the gut call changed) and a next-interview guide checked by the same leading-question rules.

The demo uses ShiftLoop: a **synthetic** startup with 5 **synthetic** interviews written by our team with Claude Code.

**Try it with no install and no key:** https://blop77.github.io/Disconfirm/demo/ is the full founder flow (both checkpoints, overrides, verdicts, a downloadable decision log) in your browser, replaying a real run recorded on Gemini's free tier on 2026-12-08 (9 calls, 18.8k tokens). No AI runs in the browser, and the page says so.

## How we built it

**See the architecture diagram in the image gallery.** Compact flow:

```
Idea + customer --(LLM, optional)--> draft hypotheses
  -> CHECKPOINT 1: founder approves   [+ gut call, locked]
  -> 1 LLM call per interview: extract quotes + interviewer questions
  -> verify.py (no LLM): verbatim check, line numbers, regex question rules
  -> 1 LLM call per hypothesis: supports / contradicts
  -> CHECKPOINT 2: founder overrides links, writes verdict + reason
  -> 1 LLM call: next-interview guide -> decision log (.md)
```

Python, Streamlit, pydantic, RapidFuzz, and the `openai` SDK pointed at OpenAI-compatible endpoints (Gemini, Groq, Ollama). No database. Retries on 429, 503 and timeouts with a visible notice; JSON repair; unknown IDs dropped. 36 offline tests with a fake LLM, including full wizard runs. `eval/run_eval.py` scores the agent against 22 hand-labelled evidence items and 5 leading questions.

**Holdout check (data unseen by the agent's prompts):** a different model, our local open-weight gpt-oss-20b, wrote 4 new interviews from our own generation prompt, without ever seeing the agent's prompts, and two blind passes labelled them. With prompts unchanged, Gemini flagged **8 of 8** leading questions in all 3 uncached runs (rules alone: 6/8, 0 false alarms; we didn't patch the rules afterwards), with 0 invented quotes. On **long interviews** (3 synthetic transcripts, 5,615 words, also written by the local model), one Gemini run took **34 s, 7 calls, 23k tokens**, with 0 invented quotes and 0 errors: cost barely grows with transcript length. We don't report evidence recall on the holdout yet: the two blind passes agreed on only 7 evidence labels, too noisy to score against, so a human is labelling them.

## Why not just ask a chatbot?

We measured it. One plain, untuned prompt to the **same free model**, given the same interviews (with line numbers) and hypotheses (3 uncached runs per set, `eval/run_baseline.py`):

| | One prompt | Disconfirm |
|---|---|---|
| Labelled evidence found (/22, in-sample) | 11–12 | **19–22** |
| **Contradicting** evidence found (/11, in-sample) | 5 | **9–11** |
| Verified quotes, unseen holdout / long interviews | 13–15 / 12–17 | 28 / 26 |
| Off-topic links | **0** | 8–13 of 28–35 |
| Volunteered a verdict ("H1 is mostly contradicted") | 7 of 9 runs | never, by design |
| Cost | **1 call, ~3k tokens, 4–11 s** | 8–9 calls, 17.5k–22.6k tokens, 38–57 s |

The single prompt is precise, cheap and fast, and in these runs it invented no quotes. But it finds about **half the contradicting evidence**, and it tells the founder what to conclude. Disconfirm trades about 6× the tokens (still €0) for roughly twice the evidence against the idea, then leaves the conclusion to the founder. The in-sample rows favour Disconfirm, whose prompts were tuned on that set; full results and caveats are in `eval/results/README.md`.

**Other tools (not tested by us):** general chat and notebook tools (ChatGPT, Claude, NotebookLM) answer whatever you ask, and nothing stops them from giving a verdict. Research repositories (Dovetail, Condens, Looppanel) are built for teams tagging many studies over time. Disconfirm is narrower: one founder, one sitting, their own hypotheses, with the evidence against shown first, a locked gut call, a critique of their own questions, and a verdict only they can write.

## Human Judgment by design

| The agent does | The founder decides | Why |
|---|---|---|
| Drafts hypotheses, if asked | Which to test (Checkpoint 1) | The founder owns the question |
| Finds, verifies and links quotes | Each link's relevance and direction, and evidence the agent missed | The model errs and misses things; overrides and additions are counted |
| Nothing | The verdict and a written reason (Checkpoint 2) | A suggested verdict would anchor the founder |
| Flags the founder's leading questions | How to interview next | "Would you pay?" gets polite answers, not evidence |

Contradicting evidence comes first because founders look for confirmation. The locked gut call lets the log show whether the founder actually updated (the demo video's gut calls were chosen to show this, so its "changed the founder's mind on 2 of 3" is a scripted illustration, not a result).

## AI Disclosure Statement

| Tool | Provider | Role | Plan | Per run |
|---|---|---|---|---|
| `gemini-3.5-flash-lite` | Google AI Studio | **Runtime (default):** draft, extract, map, guide | Free tier | Measured: 8–9 calls, 17.5k–22.6k tokens (analysis); +1 call, ~0.8k tokens (guide) |
| `openai/gpt-oss-120b` | Groq | Runtime alternative | Free tier | Measured: 8 calls, 19.7k–21.2k tokens, 96–108 s |
| `llama3.1:8b` | Ollama, local | Runtime, offline | Free, open-weight | Measured: 8 calls, 13.8k–15.7k tokens |
| Claude Code | Anthropic | Building: code, tests, synthetic data, docs, demo video | Not runtime | n/a |
| ElevenLabs | ElevenLabs | Demo video AI voiceover | Free tier, not runtime | n/a |
| `gpt-oss-20b` | LM Studio, local | Wrote the 4 holdout interviews and the 6 long interviews (Sets C and D); ran the blind labelling passes (2-pass and 3-pass majority, both too noisy to score evidence against); checked video subtitles; drafted and fact-checked text | Open-weight, not runtime | n/a |
| Claude in Chrome | Anthropic | Uploaded the video to YouTube and filled this Devpost page (team-approved) | Not runtime | n/a |
| Playwright, ffmpeg | Open source | Recorded and edited the video (not AI) | Free | n/a |

The team used no other AI tools. All AI-written code was reviewed by the team before it was committed.

No paid credits or plans at runtime. Quote verification and question detection are plain code.

## Time-Saved Report

**Task:** turn 5 interviews and 3 hypotheses into a verdict per hypothesis, backed by supporting and contradicting quotes.

- **Before:** re-read every transcript, highlight, sort quotes under each hypothesis, decide.
- **After:** approve hypotheses, review proposed evidence, override mistakes, decide.

**Measured time saving: not measured.** We did not run a timed study with real people before the deadline, so we make **no time-saving claim**. We won't estimate one either: an unmeasured number would undercut everything else on this page.

**How we would measure it (designed, not run):** a counterbalanced protocol in `submission/time-study/`. Each of at least 3 people does one interview set by hand and another with Disconfirm, in alternating order, so nobody uses the tool on interviews they've already read. It compares minutes per interview and how many labelled contradicting quotes each method surfaced, so speed can't hide missed evidence. Long-transcript sets (C and D, about 5,000+ words each) are included, and `tools/time_study.py` turns the results into a table.

**Agent time only (not a saving):** 38–57 s of analysis on the Gemini free tier, 3 uncached runs (the replay demo's run took 98 s because the free tier was busy and the client retried 8 times). Founder review time is extra.

**Quality check:** over those runs the agent found 19–22 of 22 labelled items, all in the right direction, including 9–11 of 11 contradicting ones, and showed 0 invented quotes. **In-sample:** we tuned the prompts on this small synthetic set.

## Responsible AI

- **Data:** only what the founder uploads; the sample is synthetic. No database. **Uploaded interviews are never written to disk**: the cache only replays the untouched sample, and a test checks it.
- **Privacy:** on Gemini's free tier, Google may use prompts to improve its products, and human reviewers may read them (outside the EEA, Switzerland and the UK). Use it for the sample or anonymised notes only. For real interviews, use Groq with Zero Data Retention or Ollama (nothing leaves the machine). Get consent; remove names.
- **Limitations:** it misses evidence (the founder can add what it missed at checkpoint 2). Up to 8–13 of 28–35 judged links were off-topic per our labels, mostly where two hypotheses overlap. A verified quote proves the words exist, not their context, so every quote shows its line. English, `Speaker: text` transcripts only.
- **Bias:** loud interviewees may weigh more. Every quote names its interviewee, and the board warns when fewer than 3 interviewees mention a hypothesis.
- **Failures:** rate limits trigger retries, then a clear message and the option to switch provider or run locally. Ollama works offline but finds less: evidence 16–18/22, contradicting 6–8/11, 257–313 s.

## Challenges we ran into

- **Our first prompt found 4 of 11 contradicting items.** A rewrite reached 9–11 (in-sample).
- **Over-linking:** the next version made 89 links from 32 quotes. A "stay on topic" rule roughly halved links; recall held.
- **Availability:** `gemini-2.5-flash` returned 404 on our free key; larger models hit 503s and timeouts. We pinned flash-lite and added retries.
- **Leaks we caught:** three paths could cache a founder's text to disk. Fixed, with regression tests.
- **Hosting:** Gemini's terms require paid services for apps offered to EEA users, so we did not host the app on our free key.

## Accomplishments we're proud of

- In every recorded run (16 eval runs on Gemini, Ollama and Groq, the long-interview run and the demo recording), no quote needed rejecting: the models quoted accurately. So we made the verifier fire on purpose (`eval/verifier_stress.py`, 375 quotes built from real interview lines): it rejected **60 of 60 invented** and **42 of 42 paraphrased** quotes (written by our local model), all 52 with swapped words and all 15 interviewer lines. It accepted every exact span and most typo or one-word-dropped copies, always showing the transcript's own text. The test also caught a real weakness: near-copies that flip a negation ("would" → "wouldn't") passed the 90% fuzzy match. We added a negation check, and now 12 of 12 are rejected.
- An agent with no vote, by design.
- €0 runtime, with an offline mode.
- We published our weak first result and Ollama's lower recall alongside the good numbers.

## What we learned

- Check facts in code; don't ask the model to be honest.
- Models don't surface contradicting evidence unless you ask, then measure.
- Free tiers differ a lot in what they do with your data.

## What's next

1. Run the timed study with real founders (protocol ready, ≥3 people).
2. Human evidence labels for the holdout, then report evidence recall on unseen data.
3. Tune the prompts for Groq's gpt-oss-120b on the holdout set (it finds less contradicting evidence than Gemini).
4. A live hosted version on a Groq key (the replay demo is already live).
5. Leading-question rules beyond English.

## Links

- **Demo video:** https://youtu.be/PMNwBKJ6c2I
- **Code:** https://github.com/Blop77/Disconfirm
- **Landing page:** https://blop77.github.io/Disconfirm/
- **Try it, no install:** https://blop77.github.io/Disconfirm/demo/ (replay of a real recorded run)
- **Run it live:** locally, with one free key (Gemini or Groq) or Ollama with no key. See "Run it in 2 minutes" in the README.
- **License:** MIT, so anyone can reuse it.
