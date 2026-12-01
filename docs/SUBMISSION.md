# Submission sections (required by the challenge)

> Items marked `[TODO]` must be filled with **real, measured** values before submitting. Do not estimate them from this file.

## AI Disclosure Statement

### Runtime (what the agent uses when a founder runs it)
| Model | Provider | Role in the agent | Plan | Calls per run (5 interviews, 3 hypotheses) | Tokens per run |
|---|---|---|---|---|---|
| `llama-3.3-70b-versatile` (Meta Llama, open-weight) | Groq | draft hypotheses, extract evidence, map evidence, next-interview questions | Groq **free tier** | about 10 (1 draft + 5 extract + 3 map + 1 questions) | `[TODO: from eval/results/*.json]` |
| `gemini-2.5-flash` | Google AI Studio | same role (alternative provider) | Gemini API **free tier** | about 10 | `[TODO]` |
| `llama3.1:8b` (open-weight) | Ollama, local | same role, fully offline | free, open-weight | about 10 | `[TODO]` |

Non-AI components: quote verification (RapidFuzz string matching), rule-based leading-question detection (regular expressions), Streamlit UI. **No paid credits, paid plans or subscriptions are used at runtime.**
`[TODO: confirm each provider's free-tier limits and model availability on the provider pages on the day of submission]`

### AI-assisted building (declared as required by the rules)
- **Claude Code (Anthropic)** was used to help write code, tests, synthetic sample interviews, and draft documentation. `[TODO: list any other tools the team used, e.g. ChatGPT or Copilot]`
- All AI-written code was reviewed by the team. `[TODO: confirm]`

## Time-Saved Report

**Task:** synthesising 5 customer interviews against 3 hypotheses into a verdict for each hypothesis, with supporting and contradicting quotes.

| | Before (manual) | After (Disconfirm) |
|---|---|---|
| What the founder does | Re-read every transcript, highlight quotes, sort them under each hypothesis, decide | Approve hypotheses, review the proposed evidence, override mistakes, decide |
| Measured time | `[TODO: median of N people timing a manual synthesis of samples/shiftloop]` | Agent time `[TODO]` s + founder review time `[TODO]` min (both shown in the app's decision log) |
| Time saved | `[TODO]` | |

**Method:** `[TODO: who did the manual baseline (≥ 2 people), with a timer, on the same 5 synthetic interviews. Then the same people used Disconfirm. Report every individual time, not only the best.]`
**Quality check:** the evaluation script scores how much labelled evidence the agent surfaces, so the time saved isn't bought with missed evidence: `[TODO: paste headline from eval/run_eval.py]`.

## Human Judgment

**What the agent does:** drafts hypotheses (only if asked), finds and verifies quotes, proposes whether each quote supports or contradicts a hypothesis, flags leading interview questions, drafts the next interview guide.

**What the founder decides:**
1. **Which hypotheses to test** (Checkpoint 1). Nothing is analysed until they are approved.
2. **Whether each piece of evidence is relevant and in which direction.** Every link can be flipped or rejected, and the number of overrides is recorded in the decision log.
3. **The verdict on every hypothesis** (Checkpoint 2): validated, invalidated or need more data, with a **written rationale** and an optional "what would change my mind".

**Why it is designed this way:**
- *Contradicting evidence is shown first* because founders tend to look for confirmation. The agent is built to weaken that bias, not to amplify it.
- *The agent never proposes a verdict.* A suggested verdict would anchor the founder. Deciding whether a market is worth pursuing is a judgment call about risk, which the founder must own.
- *It also critiques the founder's own interview questions*, because "Would you pay for this?" produces polite answers, not evidence.
- *The rationale is required* so the decision log records the founder's reasoning, not only a click.

## Responsible AI

**Data used.** Only the transcripts the founder uploads. The sample project is entirely **synthetic** (fictional people and businesses, written by the team). Disconfirm has no database. Analysis results live in the browser session. **However, model responses (which contain quotes from the transcripts) are cached on the disk of the machine running the app (`.cache/llm`).** On your own laptop that is your disk. On a shared deployment it would be the host's disk. `[TODO: before deploying, disable the cache for uploaded files (keep it for the synthetic sample) and update this paragraph]`

**Privacy.** Real interview transcripts contain personal data about interviewees. Founders should get consent and remove names or identifying details before uploading. Text sent to Groq or Gemini is processed under that provider's terms, and free tiers may have different data-use terms than paid plans: `[TODO: check and summarise each provider's free-tier data-use terms]`. For sensitive interviews, use **Ollama mode**: nothing leaves the founder's machine.

**Known limitations and failure cases.**
- **Missed evidence:** the model can overlook relevant quotes. Measured recall on the sample: `[TODO]`. The founder should still skim transcripts for anything critical.
- **Wrong direction:** the model can call evidence "supporting" when it is partial or hedged ("Maybe… I don't know"). The prompt pushes toward treating partial evidence as contradicting, and the founder can flip any link.
- **Quote verification is a guarantee of *existence*, not of *meaning*:** a verified quote can still be taken out of context. Each quote shows its line number so the founder can check it.
- **Small samples:** 5 interviews are not a market. The thin-evidence warning appears below 3 interviewees, but even 3 is a weak basis for a decision.
- **Language and format:** tested on English, `Speaker: text` transcripts. The leading-question rules are English-only. Other languages depend on the model.
- **Bias:** the model may weigh articulate or emphatic interviewees more heavily, and it inherits biases from its training data. The evidence counts show how many distinct interviewees support each side so one loud voice is visible.
- **Availability:** free tiers have rate limits. The app shows a clear message, caches results, and lets you switch provider or run locally.
