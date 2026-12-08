# Evaluation results

Every file here is a real, uncached run of `python -m eval.run_eval --provider gemini --no-cache`.
Model: `gemini-3.5-flash-lite` on the Gemini API **free tier**. Date: 2026-12-01.
Data: the 5 **synthetic** ShiftLoop interviews, scored against `samples/shiftloop/gold.json` (22 evidence items, 5 leading questions).

## Prompt versions

| Prompt version | Run file(s) | Evidence found (/22) | Contradicting found (/11) | Total links | Off-topic links* | Tokens | Wall time |
|---|---|---|---|---|---|---|---|
| v1 (first draft) | `…165825` | 12 | 4 | 14 | not measured | 10.8k | 16 s |
| v2 (extract disconfirming facts, label every observation) | `…165944`, `…170027`, `…170106` | 19–22 | 9–11 | 76–94 | not measured | 16–18k | 26–38 s |
| **v3 (current: also "stay on topic")** | `…170442`, `…170545`, `…170638` | **19–22** | **9–11** | **35–45** | **8–13 of 28–35 judged** | **17.5–22.6k** | **38–57 s** |

\* *Off-topic* means a link from a quote to a hypothesis that the gold labels do not assign to that quote. Only quotes on labelled lines are judged. On inspection, most off-topic links in v3 fall where H1 (time spent) and H2 (current way is painful) overlap, which our single-hypothesis labels don't capture. So this figure is a **strict upper bound** on wrong links, not an exact error rate.

Across all v3 runs: every evidence item found had the right direction (supports or contradicts). There were **0** invented quotes, all 5 labelled leading questions were flagged (6 flags in total), and each run used 8–9 calls.

## Why the numbers moved
- **v1 → v2:** the first run showed the agent found only 4 of 11 contradicting items, which is the weakest result possible for a product about disconfirmation. The prompts were changed (general principles, no wording copied from the gold labels) to extract "it works fine / a different problem matters more" facts and to label every observation.
- **v2 → v3:** a live run in the app showed v2 over-linking (89 links from 32 quotes; for example, price quotes linked to the time-spent hypothesis). v3 tells the model that a quote on a different topic is irrelevant. Links dropped by about half and recall held.

## Caveats (please read)
- **These are in-sample numbers.** The prompts were revised after looking at misses on this same labelled set, and the same team wrote the transcripts, the labels and the prompts. A holdout set written and labelled by someone else is the next step.
- **Small set:** 5 short interviews (about 1,100 words in total), 22 labelled items.
- **Not deterministic:** results vary from run to run (temperature 0.1), which is why we report ranges over 3 runs, not the best run.
- Groq: see the Groq section below (2026-12-08).

## Ollama, local (`llama3.1:8b`, offline), 2026-12-06

Same script, same prompts (v3), same synthetic set, 3 uncached runs: `ollama-20261206-223214`, `…223702`, `…224215`. Hardware: Apple M5 Pro laptop.

| Evidence found (/22) | Right direction | Contradicting found (/11) | Supporting found (/11) | Total links | Off-topic links* | Leading questions flagged | Invented quotes shown | Calls | Tokens | Wall time |
|---|---|---|---|---|---|---|---|---|---|---|
| 16–18 | 15–18 | **6–8** | 8–11 | 38–48 | 12–19 of 30–35 judged | 5/5 (13–14 flags in total) | 0 | 8 | 13.8k–15.7k | 257–313 s |

**What this means:** the offline mode works end to end and never showed an invented quote, but the small local model finds clearly less evidence than Gemini, and above all **less contradicting evidence (6–8 of 11 vs 9–11)**, which is the evidence this product exists to surface. It also links more off-topic and raises 13–14 leading-question flags against 5 labelled ones (Gemini: 6), so more of its flags are noise. It is about 5–7× slower on a laptop. Recommendation: use Ollama for privacy-sensitive interviews, and skim the transcripts yourself for objections the model missed. The prompts were not tuned for this model.

## Holdout (unseen interviews), 2026-12-08

**Set:** `samples/holdout/`, 4 **synthetic** interviews written by a different model, the team's local open-weight `gpt-oss-20b`. It never saw Disconfirm's prompts or outputs; see `samples/holdout/README.md`. Gemini free tier (`gemini-3.5-flash-lite`), prompts v3 unchanged, 3 uncached runs: `holdout-gemini-20261208-000632`, `…000705`, `…000800`.

| Measure | Result |
|---|---|
| Leading questions flagged (rules + LLM) | **8/8 in all 3 runs** (9 flags each, so 1 extra) |
| Leading questions flagged, rules only (no LLM) | 6/8, 0 false alarms. Both misses have the form "Would **a** … be helpful/useful?". We did **not** change the rules after seeing this. |
| Invented quotes shown | 0 (0 discarded) |
| Cost | 7 calls, 15.5k tokens, 29–52 s |

**Evidence recall on the holdout is not reported.** The two blind labelling passes agreed on only 7 evidence items (Jaccard 0.16), and some are questionable, so scoring against them would be misleading. The `evidence_*` fields in the holdout result files exist but are not a measurement. Human labels are pending (`samples/holdout/LABELLING.md`).

## Long interviews (robustness on length), 2026-12-08

**Set:** `samples/long/`, 3 **synthetic** interviews of 1,514–2,199 words (5,615 in total), written by the local gpt-oss-20b (`eval/make_long_set.py`). One uncached Gemini free-tier run (`long-gemini-*.json`):

| Measure | Result |
|---|---|
| Time · calls · tokens | **34 s · 7 calls · 23.2k tokens** (1 retry) |
| Verified quotes · links | 26 quotes · 23 links (contradicting links: 10) |
| Invented quotes shown · errors | **0 · 0** |
| Leading-question flags | 18. **Not scored:** there are no reliable labels for this set, and 18 may include over-flagging. |

**Why there's no recall here:** we tried labelling with 3 blind passes of the local 20B model (majority vote) on the holdout, and agreement was too low to trust (pairwise Jaccard 0.08–0.42; see `samples/holdout/README.md`). Long-set recall needs human labels.

## Single-prompt baseline: is a pipeline worth it? (2026-12-08)

**What we compared.** `eval/run_baseline.py` sends **one plain prompt** to the **same model** (`gemini-3.5-flash-lite`, free tier, same client and temperature): the hypotheses, the transcripts **with line numbers**, and a request for supporting and contradicting quotes, leading questions and "any notes". The prompt was written once and **not tuned**. Giving it line numbers is generous: a founder pasting raw text into a chat tool usually has none. It is scored against the same gold labels: 3 uncached runs per set, files `baseline-*`.

**Caveat:** on the ShiftLoop set Disconfirm's prompts were tuned and the baseline's weren't, so that comparison favours Disconfirm. The holdout and long sets have no reliable evidence labels, so only quote counts and quote accuracy are compared there.

| ShiftLoop set (in-sample) | Single prompt | Disconfirm (v3) |
|---|---|---|
| Evidence found (/22), all in the right direction | 11–12 | **19–22** |
| Contradicting found (/11) | 5 | **9–11** |
| Supporting found (/11) | 6–7 | 10–11 |
| Off-topic links* | **0 of 11–12 judged** | 8–13 of 28–35 judged |
| Quotes not in the transcripts | 0 | 0 shown (0 needed rejecting) |
| Wrong line numbers | 0 (it was given numbered lines) | n/a: computed by code |
| Leading questions flagged | 5/5 (5 flags) | 5/5 (6 flags) |
| Volunteers a verdict in its notes | 1 of 3 runs ("H3 has mixed validation") | never, by design |
| Calls · tokens · time | **1 · 3.1k–3.2k · 4–11 s** | 8–9 · 17.5k–22.6k · 38–57 s |

| Unseen sets | Single prompt | Disconfirm |
|---|---|---|
| Holdout (4 interviews): verified quotes | 13–15 | 28 |
| Holdout: leading questions flagged | 8/8 | 8/8 |
| Long (3 interviews, 5,615 words): verified quotes | 12–17 | 26 (1 run) |
| Long: interviewer lines offered as customer evidence | 1 in 1 of 3 runs (the interviewer's own "would you pay 30 euros per month?") | 0: interviewer lines are excluded in code |
| Quotes not in the transcripts, wrong line numbers | 0, 0 | 0 |
| Volunteers a verdict in its notes | 6 of 6 runs (e.g. "H1 is mostly contradicted", "H2 is strongly supported") | never |

**What this shows.**
- A single prompt on the same model is **precise and fast**. In these runs it invented no quotes and gave correct line numbers. A founder who only wants a few strong quotes gets them in seconds.
- It surfaces **about half the evidence**, and **about half the contradicting evidence** (5 of 11 versus 9–11), which is the evidence this product exists to find. On the unseen sets it returned roughly half as many verified quotes. Disconfirm pays for this recall with 8–9 calls, about 6× the tokens and more off-topic links, which the founder then rejects at checkpoint 2.
- Asked for "notes", it **volunteered a judgment on a hypothesis in 7 of 9 runs**. Disconfirm is built never to do that: the founder writes every verdict.
- What the baseline did better: precision (no off-topic links), cost, and one useful insight outside the hypotheses (staff adoption) in its notes.
- In these runs, the verifier and code-computed line numbers didn't change the outcome, because the model quoted accurately. They are guarantees for messier transcripts and weaker models, not something this test measured.

The verdict count comes from reading the notes field of each run; the files keep the full text.

## Groq, free tier (`openai/gpt-oss-120b`), 2026-12-08

Same script, prompts v3 unchanged (not tuned for this model), same synthetic set. Groq retired our original Groq model (`llama-3.3-70b-versatile`) on 2026-08-16, so this is its recommended replacement.

**First run (`groq-20261208-130353`): 3 of 8 steps failed** on the free plan's 8K tokens/minute cap. The client waited only 4 s and 8 s before giving up, and the model spent most tokens reasoning (11.6k completion vs 5.0k prompt). We fixed both: the client now waits as long as the provider's `retry-after` asks, up to 5 attempts, and Groq's gpt-oss runs at low reasoning effort. Both fixes have regression tests. That failed run is kept, not counted below.

3 uncached runs after the fix (`…130622`, `…130900`, `…131139`):

| Evidence found (/22) | Right direction | Contradicting found (/11) | Supporting found (/11) | Total links | Off-topic links* | Leading questions flagged | Invented quotes shown | Calls | Tokens | Wall time | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 14–20 | 14–19 | **5–9** | 9–10 | 29–64 | 9–25 of 23–45 judged | 5/5 (6–8 flags) | 0 (0 discarded) | 8 | 19.7k–21.2k | 96–108 s | 0 |

**What this means:** the Groq path works end to end on the free plan, but it is **weaker and less stable than Gemini**: contradicting recall is 5–9 of 11 (Gemini 9–11), and one run over-linked (64 links from 36 quotes). Runs take 96–108 s because the client waits for the tokens/minute window. It's a reasonable choice where Gemini's free tier isn't allowed (EEA/UK/Switzerland) or for privacy, but skim the transcripts for objections it missed. The prompts were tuned on Gemini, not on this model.

## Verifier stress test (2026-12-08)

The models quoted accurately in every recorded run, so `verify.locate_quote` never had to reject anything there. `eval/verifier_stress.py` makes it fire on purpose. It takes 60 interviewee lines (12+ words, seed 7) from all four synthetic sets and builds quotes from them: some mechanically, some written by the local gpt-oss-20b in batches of 10. File: `verifier-stress-20261208-182001.json`, which includes the local model's raw output.

| Quote given to the verifier | n | Result |
|---|---|---|
| Exact span of a real line | 60 | 60 accepted (exact) |
| One word dropped | 60 | 40 accepted as "approximate", 20 rejected |
| Two letters swapped (typo) | 56 | 56 accepted as "approximate" |
| A negation flipped ("would" → "wouldn't") | 12 | **12 rejected** (before the fix below: 12 of 12 *accepted*) |
| Two content words replaced | 52 | 52 rejected |
| Paraphrase: same meaning, different words (local model) | 42 | **42 rejected** |
| Invented: plausible but never said (local model) | 60 | **60 rejected** |
| A "paraphrase" that mostly reused the speaker's words (Jaccard ≥ 0.5) | 18 | 12 accepted (9 exact, 3 approximate), 6 rejected |
| The interviewer's own line, quoted exactly | 15 | 15 rejected as evidence |
| Accepted, but the text shown is not the transcript's own | | **0** |

**What it found:** a near-copy that flips one negation is over 90% similar as a string, so the fuzzy match accepted all 12. The founder would still have seen the transcript's real words, because the app stores and maps the source text, never the model's wording. But the model had misread the line. `verify.py` now compares negation parity on the aligned span and rejects such matches. A regression test covers it, and the mechanical cases above are unchanged.

**Regression check after the fix:** one uncached Gemini run (`gemini-20261208-182224`) found 22/22 evidence items, 11/11 contradicting, 5/5 leading questions, and 0 discarded quotes. It made 11 off-topic links of 33 judged. It took 136 s because the free tier was busy (8 retries).

**Limits:** these are synthetic lines and a 20B model's paraphrases. Paraphrases are rejected by design (the founder sees only words the interviewee said), which also means a correct but loose quote from a model is dropped and counted.

