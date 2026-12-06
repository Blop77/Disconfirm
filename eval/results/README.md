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
- Groq was **not** evaluated yet (no key).

## Ollama, local (`llama3.1:8b`, offline), 2026-12-06

Same script, same prompts (v3), same synthetic set, 3 uncached runs: `ollama-20261206-223214`, `…223702`, `…224215`. Hardware: Apple M5 Pro laptop.

| Evidence found (/22) | Right direction | Contradicting found (/11) | Supporting found (/11) | Total links | Off-topic links* | Leading questions flagged | Invented quotes shown | Calls | Tokens | Wall time |
|---|---|---|---|---|---|---|---|---|---|---|
| 16–18 | 15–18 | **6–8** | 8–11 | 38–48 | 12–19 of 30–35 judged | 5/5 (13–14 flags in total) | 0 | 8 | 13.8k–15.7k | 257–313 s |

**What this means:** the offline mode works end to end and never showed an invented quote, but the small local model finds clearly less evidence than Gemini, and above all **less contradicting evidence (6–8 of 11 vs 9–11)**, which is the evidence this product exists to surface. It also links more off-topic and raises 13–14 leading-question flags against 5 labelled ones (Gemini: 6), so more of its flags are noise. It is about 5–7× slower on a laptop. Recommendation: use Ollama for privacy-sensitive interviews, and skim the transcripts yourself for objections the model missed. The prompts were not tuned for this model.
