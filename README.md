<p align="center">
  <img src="docs/assets/banner.svg" alt="Disconfirm: your interviews said no. You just didn't hear it." width="100%">
</p>

<p align="center">
  <b>A customer-discovery evidence agent that leaves every verdict to the founder.</b><br>
  Built for the <a href="https://ai-agents-founders-hetic-26.devpost.com/">AI Agents for Founders Challenge, HETIC 2026</a>.
</p>

<p align="center">
  <img alt="Runtime: free models only" src="https://img.shields.io/badge/runtime-free%20models%20only-3DD68C?style=flat-square&labelColor=15151C">
  <img alt="Gemini free tier, tested" src="https://img.shields.io/badge/Gemini%20free%20tier-tested-FF5A47?style=flat-square&labelColor=15151C">
  <img alt="Ollama offline mode" src="https://img.shields.io/badge/Ollama-offline%20mode-9A9AA8?style=flat-square&labelColor=15151C">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-9A9AA8?style=flat-square&labelColor=15151C">
  <img alt="Human checkpoints: 2" src="https://img.shields.io/badge/human%20checkpoints-2-FF5A47?style=flat-square&labelColor=15151C">
</p>

<p align="center">
  <a href="#run-it"><b>Run it free</b></a> ·
  <a href="https://blop77.github.io/Disconfirm/"><b>Live landing page</b></a> ·
  <a href="eval/results/README.md">Measured results</a> ·
  <a href="docs/SUBMISSION.md">AI disclosure &amp; limits</a>
</p>

Founders run customer interviews to test their assumptions, then spend hours re-reading notes. They also tend to remember the quotes that agree with them. Disconfirm reads the interviews and pulls out **verified, word-for-word quotes**. It lays out the evidence **for and against** each hypothesis, with *contradicting evidence first*, and flags the founder's own leading questions. Then it stops: **the founder reviews every link and writes every verdict.**

> For **early-stage founders doing customer discovery** who need to **turn interviews into honest decisions about their hypotheses**, Disconfirm speeds up interview synthesis (time saving being measured, see [docs/SUBMISSION.md](docs/SUBMISSION.md#time-saved-report)) by **extracting verified quotes, mapping them for and against each hypothesis with disconfirming evidence first, and leaving every verdict to the founder.**

## How it works

```mermaid
flowchart LR
    A[Idea + customer] -->|LLM drafts| B[Hypotheses]
    B --> C{{"🧑‍⚖️ Checkpoint 1<br/>founder edits & approves"}}
    C --> D[Upload interviews<br/>.txt / .md / .vtt]
    D -->|1 LLM call per interview| E[Extract observations<br/>+ leading questions]
    E --> F[["verify.py (no LLM)<br/>quote must exist word-for-word<br/>line numbers computed in code<br/>rule-based question check"]]
    F -->|1 LLM call per hypothesis| G[Map: supports / contradicts]
    G --> H{{"🧑‍⚖️ Checkpoint 2<br/>founder overrides links,<br/>writes verdict + rationale"}}
    H -->|1 LLM call| I[Next-interview guide<br/>self-checked for leading questions]
    I --> J[Decision log .md]
```

| Step | Who decides | Safeguard |
|---|---|---|
| Hypotheses | **Founder** approves (the agent can only draft) | Nothing runs before approval |
| Evidence extraction | Agent | Quotes not found word-for-word in the transcript are **discarded and counted**. Line numbers come from code, not the model. Interviewer lines can't count as evidence. |
| Evidence mapping | Agent proposes | Unknown IDs and labels are dropped. Contradicting evidence is shown first. A thin-evidence warning appears below 3 interviewees. |
| Verdict | **Founder only** | The agent never pre-selects a verdict. A written rationale is required. "What would change your mind?" prompt. |
| Next questions | Agent drafts | Its own questions pass through the same leading-question rules it applies to the founder |

About 2 + *interviews* + *hypotheses* LLM calls per run (10 for the sample). Responses are cached locally, so a re-run costs no tokens.

## Run it

Requires Python 3.10+ and **one free model option**:

| Option | Cost | Setup |
|---|---|---|
| **Google Gemini free tier (tested, default)** | free tier | Create a key at aistudio.google.com and set `GEMINI_API_KEY`. Uses `gemini-3.5-flash-lite` |
| Groq free tier (not yet evaluated) | free tier | Create a key at console.groq.com and set `GROQ_API_KEY` |
| Ollama, local | free, open-weight, offline | Install Ollama, then `ollama pull llama3.1:8b` |

```bash
git clone <repo-url> disconfirm && cd disconfirm
```

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
cp .env.example .env   # then put ONE free key in .env (or use Ollama: no key)
```

```bash
.venv/bin/streamlit run app.py
```

In the app, click **Try the sample**, then **Approve hypotheses**, then **Use sample interviews**, then **Analyse**. You can also paste your own free key in the sidebar; it is kept only in your browser session.

### Tests and evaluation

```bash
.venv/bin/pytest -q                                   # 17 offline tests, fake LLM, no key
```

```bash
.venv/bin/python -m eval.run_eval --provider gemini   # scores the agent against hand-written labels
```

`eval/run_eval.py` compares the agent's output on the synthetic interviews with `samples/shiftloop/gold.json` (22 labelled evidence items, 5 leading questions). It reports evidence found, the share with the right direction (supporting or contradicting), questions flagged, discarded quotes, calls and tokens. The label set is small and was written by the team, so treat it as a sanity check, not a benchmark.

## Project layout

```
app.py                  Streamlit wizard (4 steps, 2 human checkpoints)
disconfirm/llm.py       free-provider client: usage counter, cache, JSON repair, rate-limit handling
disconfirm/pipeline.py  draft → extract → map → next questions (each a testable function)
disconfirm/verify.py    deterministic quote verification + leading-question rules
disconfirm/report.py    Markdown decision log
samples/shiftloop/      SYNTHETIC demo project + gold labels
eval/run_eval.py        measured accuracy against gold labels
tests/                  offline tests with a fake LLM
docs/SUBMISSION.md      AI disclosure, time-saved report, human judgment, responsible AI
```

## Honest limits

See [docs/SUBMISSION.md](docs/SUBMISSION.md#responsible-ai). In short: Disconfirm only knows what is in the transcripts. Small free models miss evidence or label it in the wrong direction (which is why the founder reviews every link). It is tuned for English text with `Speaker: text` lines. All sample data is synthetic.
