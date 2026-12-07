# Submission sections (required by the challenge)

**Demo video (≤3 min, shows both checkpoints):** https://youtu.be/PMNwBKJ6c2I (YouTube, Unlisted, uploaded 2026-12-07)

**Free test path for judges:** https://blop77.github.io/Disconfirm/demo/ (no install, no key: replays a real Gemini free-tier run recorded 2026-12-08). Live: run locally with a free key or Ollama (README).

> Items marked `[TODO]` must be filled with **real, measured** values before submitting. Do not estimate them from this file.

## AI Disclosure Statement

### Runtime (what the agent uses when a founder runs it)
| Model | Provider | Role in the agent | Plan | Calls per run (5 interviews, 3 hypotheses) | Tokens per run |
|---|---|---|---|---|---|
| **`gemini-3.5-flash-lite`** (tested, default for Gemini) | Google AI Studio | draft hypotheses, extract evidence, map evidence, next-interview questions | Gemini API **free tier** | **measured: 8–9 for analysis + 1 for the interview guide** (+1 if the founder asks for drafted hypotheses) | **measured: 17.5k–22.6k for analysis + about 0.8k for the guide** (3 runs, see `eval/results/`) |
| `llama-3.3-70b-versatile` (Meta Llama, open-weight) | Groq | same role (alternative provider) | Groq **free tier** | about 10 (estimate) | `[TODO: not yet run]` |
| `llama3.1:8b` (open-weight) | Ollama, local | same role, fully offline | free, open-weight | **measured: 8 for analysis** | **measured: 13.8k–15.7k for analysis**, 257–313 s on a laptop (3 runs, 2026-12-06; recall is lower than Gemini, see `eval/results/README.md`) |

Measured on 2026-12-01, uncached, on the synthetic sample: analysis took 38–57 s of wall time (including free-tier latency and retries).
Model availability note: `gemini-2.5-flash` returned 404 for our free key on 2026-12-01, and the larger Gemini and Gemma models returned 503 (overloaded) or timed out in that test, so we pinned `gemini-3.5-flash-lite`. The client retries on 429, 503 and timeouts with backoff, then shows a clear message.

Non-AI components: quote verification (RapidFuzz string matching), rule-based leading-question detection (regular expressions), Streamlit UI. **No paid credits, paid plans or subscriptions are used at runtime.**
`[TODO: confirm each provider's free-tier limits and model availability on the provider pages on the day of submission]`

### AI-assisted building (declared as required by the rules)
- **Claude Code (Anthropic)** was used to help write code, tests, synthetic sample interviews and documentation, and to record and edit the demo video. `[TODO: list any other tools the team used, e.g. ChatGPT or Copilot, or any used for the "unslop/impeccable" landing-page passes]`
- **ElevenLabs** (free tier, voice "Harper Lawson", model `eleven_multilingual_v2`) generated the **AI voiceover of the demo video**. The video credits it on its end card. It is not part of the agent's runtime.
- **`openai/gpt-oss-20b`** (open-weight, run locally in LM Studio) checked the demo video's subtitles and captions against the script and the measured numbers. It is not part of the agent's runtime.
- **Playwright + headless Chromium** recorded the demo video, and **ffmpeg** edited it. These are not AI tools.
- All AI-written code was reviewed by the team. `[TODO: confirm]`

## Time-Saved Report

**Task:** synthesising 5 customer interviews against 3 hypotheses into a verdict for each hypothesis, with supporting and contradicting quotes.

| | Before (manual) | After (Disconfirm) |
|---|---|---|
| What the founder does | Re-read every transcript, highlight quotes, sort them under each hypothesis, decide | Approve hypotheses, review the proposed evidence, override mistakes, decide |
| Measured time | `[TODO: median of N people timing a manual synthesis of samples/shiftloop]` | Agent time `[TODO]` s + founder review time `[TODO]` min (both shown in the app's decision log) |
| Time saved | `[TODO]` | |

**Method:** `[TODO: who did the manual baseline (≥ 3 people), with a timer, on the same 5 synthetic interviews. Then the same people used Disconfirm. Report every individual time, not only the best.]`
**Quality check:** the evaluation script scores how much labelled evidence the agent surfaces, so the time saved isn't bought with missed evidence. Over 3 runs on the synthetic sample (in-sample, see caveats in `eval/results/README.md`), the agent found **19–22 of 22** labelled evidence items, all of them in the right direction, including **9–11 of 11 contradicting** items. It invented **0** quotes.

## Human Judgment

**What the agent does:** drafts hypotheses (only if asked), finds and verifies quotes, proposes whether each quote supports or contradicts a hypothesis, flags leading interview questions, drafts the next interview guide.

**What the founder decides:**
1. **Which hypotheses to test** (Checkpoint 1). Nothing is analysed until they are approved.
   - Optionally, a **gut call on each hypothesis before seeing any evidence**. It locks once the analysis runs, and the decision log shows whether the evidence changed the founder's mind ("changed on 1 of 3").
2. **Whether each piece of evidence is relevant and in which direction.** Every link can be flipped or rejected, and the number of overrides is recorded in the decision log.
3. **The verdict on every hypothesis** (Checkpoint 2): validated, invalidated or need more data, with a **written rationale** and an optional "what would change my mind".

**Why it is designed this way:**
- *Contradicting evidence is shown first* because founders tend to look for confirmation. The agent is built to weaken that bias, not to amplify it.
- *The agent never proposes a verdict.* A suggested verdict would anchor the founder. Deciding whether a market is worth pursuing is a judgment call about risk, which the founder must own.
- *It also critiques the founder's own interview questions*, because "Would you pay for this?" produces polite answers, not evidence.
- *The rationale is required* so the decision log records the founder's reasoning, not only a click.
- *The gut call comes first and can't be edited afterwards*, so a founder can see whether they actually updated on the evidence or just confirmed what they already believed.

## Responsible AI

**Data used.** Only the transcripts the founder uploads. The sample project is entirely **synthetic** (fictional people and businesses, written by the team). Disconfirm has no database. Analysis results live in the browser session. **Uploaded interviews are never written to disk:** the response cache (`.cache/llm`) is only used for the synthetic sample, so the demo can replay it without spending free-tier quota. An automated test checks that a run on uploaded interviews has the cache turned off.

**Privacy.** Real interview transcripts contain personal data about interviewees. Founders should get consent and remove names or identifying details before uploading. Text sent to Groq or Gemini is processed under that provider's terms, and the free tiers differ (checked 2026-12-06 on the provider pages):
- **Gemini API, unpaid tier** ([terms](https://ai.google.dev/gemini-api/terms), effective 2026-03-23): Google uses prompts and responses "to provide, improve, and develop Google products and services and machine learning technologies", and "human reviewers may read, annotate, and process your API input and output" (after disconnecting it from the account). Google's own advice: "Do not submit sensitive, confidential, or personal information to the Unpaid Services." In the EEA, Switzerland and the UK, the paid data-use terms apply even to free usage, so prompts are not used to improve products there.
- **Groq** ([your data](https://console.groq.com/docs/your-data)): by default Groq does not keep inference inputs or outputs. It may log them for up to 30 days only when troubleshooting errors or investigating abuse, and any account can turn on Zero Data Retention in Data Controls. The page does not mention training on customer data.

So for real interviews, **Groq with Zero Data Retention or Ollama** is the safer choice, and Gemini's free tier is only suitable for the synthetic sample or fully anonymised notes. For sensitive interviews, use **Ollama mode**: nothing leaves the founder's machine.

**Known limitations and failure cases.**
- **Missed evidence:** the model can overlook relevant quotes. It found 19–22 of 22 labelled items over 3 runs (in-sample, on synthetic data; the first prompt version found only 12). The founder should still skim transcripts for anything critical.
- **Over-linking:** the model sometimes links a quote to a hypothesis it doesn't really bear on. In the current version, up to 8–13 of 28–35 judged links went to a hypothesis our labels did not assign. Most of these are where two hypotheses overlap, but some are real errors. That is why every link can be marked "Not relevant".
- **Wrong direction:** the model can call evidence "supporting" when it is partial or hedged ("Maybe… I don't know"). The prompt pushes toward treating partial evidence as contradicting, and the founder can flip any link.
- **Quote verification is a guarantee of *existence*, not of *meaning*:** a verified quote can still be taken out of context. Each quote shows its line number so the founder can check it.
- **Small samples:** 5 interviews are not a market. The thin-evidence warning appears below 3 interviewees, but even 3 is a weak basis for a decision.
- **Language and format:** tested on English, `Speaker: text` transcripts. The leading-question rules are English-only. Other languages depend on the model.
- **Bias:** the model may weigh articulate or emphatic interviewees more heavily, and it inherits biases from its training data. The evidence counts show how many distinct interviewees support each side so one loud voice is visible.
- **Availability:** free tiers have rate limits. The app shows a "retrying" notice during backoff, then a clear message, and lets you switch provider or run locally.
