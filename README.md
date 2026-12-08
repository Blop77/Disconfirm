<p align="center">
  <a href="https://blop77.github.io/Disconfirm/"><img src="docs/assets/banner.svg" alt="Disconfirm: your interviews said no. You just didn't hear it." width="100%"></a>
</p>

<p align="center">
  <img src="docs/assets/logo.svg" alt="" width="56" height="56"><br>
  <b>A customer-discovery agent that shows founders the evidence <i>against</i> their hypotheses first,<br>and leaves every verdict to them.</b>
</p>

<p align="center">
  <a href="https://blop77.github.io/Disconfirm/"><img alt="Live site" src="https://img.shields.io/badge/live%20site-blop77.github.io-FF5A47?style=for-the-badge&labelColor=15151C"></a>
  <a href="https://blop77.github.io/Disconfirm/demo/"><img alt="Try the demo, no install" src="https://img.shields.io/badge/try%20the%20demo-no%20install-EDEDF2?style=for-the-badge&labelColor=15151C"></a>
  <a href="#-run-it-in-2-minutes"><img alt="Run it free" src="https://img.shields.io/badge/run%20it-free-3DD68C?style=for-the-badge&labelColor=15151C"></a>
</p>

<p align="center">
  <img alt="Runtime: free models only" src="https://img.shields.io/badge/runtime-free%20models%20only-3DD68C?style=flat-square&labelColor=15151C">
  <img alt="Gemini free tier, tested" src="https://img.shields.io/badge/Gemini%20free%20tier-tested-FF5A47?style=flat-square&labelColor=15151C">
  <img alt="Ollama offline mode" src="https://img.shields.io/badge/Ollama-offline%20mode-9A9AA8?style=flat-square&labelColor=15151C">
  <img alt="Human checkpoints: 2" src="https://img.shields.io/badge/human%20checkpoints-2-FF5A47?style=flat-square&labelColor=15151C">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-9A9AA8?style=flat-square&labelColor=15151C">
  <img alt="Streamlit" src="https://img.shields.io/badge/UI-Streamlit-9A9AA8?style=flat-square&labelColor=15151C">
</p>

<p align="center">
  <a href="#-why">Why</a> ·
  <a href="#-see-it">See it</a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="#-measured-not-claimed">Measured</a> ·
  <a href="#-run-it-in-2-minutes">Run it</a> ·
  <a href="#-honest-limits">Limits</a> ·
  <a href="docs/SUBMISSION.md">AI disclosure</a>
</p>

<p align="center"><sub>Built for the <a href="https://ai-agents-founders-hetic-26.devpost.com/">AI Agents for Founders Challenge, HETIC 2026</a>.</sub></p>

<br>

## ⚡ Why

Founders run customer interviews to test their assumptions, then re-read their notes to decide. They also tend to remember the quotes that agree with them.

**Disconfirm** reads the interviews and pulls out **verified, word-for-word quotes**. It lays out the evidence **for and against** each hypothesis, with *contradicting evidence first*, and flags the founder's own leading questions. Then it stops: **the founder reviews every link and writes every verdict.**

<table>
<tr>
<td width="33%" valign="top">

**🔴 Bad news first**<br>
<sub>Contradicting quotes are always listed above supporting ones, so the evidence you'd rather not see can't be skipped.</sub>

</td>
<td width="33%" valign="top">

**🔒 Quotes you can trust**<br>
<sub>Code checks every quote against the transcript: exact, or a near-exact match (≥90%) within one line, marked "approximate". Anything else is discarded and counted.</sub>

</td>
<td width="33%" valign="top">

**🧑‍⚖️ The agent has no vote**<br>
<sub>Two human checkpoints. The verdict is never pre-selected, and you have to write down why.</sub>

</td>
</tr>
</table>

## 👀 See it

<p align="center"><img src="docs/assets/screen-board.jpg" alt="Evidence board: contradicting quotes first, each verified against its line" width="100%"></p>
<p align="center"><sub><b>Evidence board</b>: contradicting quotes first, each one verified against its transcript line. You can override any of them.</sub></p>

<table>
<tr>
<td width="50%" align="center"><img src="docs/assets/screen-hypotheses.jpg" alt="Step 1: write and approve hypotheses"><br><sub><b>Checkpoint 1</b>: you write and approve the hypotheses</sub></td>
<td width="50%" align="center"><img src="docs/assets/screen-verdict.jpg" alt="Checkpoint 2: the founder writes the verdict"><br><sub><b>Checkpoint 2</b>: your verdict and your reasons. The agent has no vote.</sub></td>
</tr>
</table>

<sub>Screenshots of a real run on the Gemini free tier, using the project's <b>synthetic</b> sample interviews. The verdict text was typed by us for the screenshot.</sub>

## 🧭 How it works

```mermaid
%%{init: {'theme':'dark','themeVariables':{'primaryColor':'#15151C','primaryTextColor':'#EDEDF2','primaryBorderColor':'#FF5A47','lineColor':'#9A9AA8','fontFamily':'Inter, sans-serif'}}}%%
flowchart TD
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
| Gut call (optional) | **Founder** | Recorded before any evidence is shown and locked after. The decision log says whether the evidence changed the founder's mind. |
| Evidence extraction | Agent | Quotes not found in the transcript (exactly, or ≥90% similar within one line, marked "approximate") are **discarded and counted**. Line numbers come from code, not the model. Interviewer lines can't count as evidence. |
| Evidence mapping | Agent proposes | Unknown IDs and labels are dropped. Contradicting evidence is shown first. A thin-evidence warning appears below 3 interviewees. |
| Verdict | **Founder only** | The agent never pre-selects a verdict. A written rationale is required. "What would change your mind?" prompt. |
| Next questions | Agent drafts | Its own questions pass through the same leading-question rules it applies to the founder |

## 📏 Measured, not claimed

3 uncached runs on the Gemini API free tier (`gemini-3.5-flash-lite`), using the 5 synthetic sample interviews and 22 hand-labelled evidence items. Details are in [eval/results](eval/results/README.md).

| Metric | Result |
|---|---|
| Labelled evidence found | **19–22 / 22**, all in the right direction |
| Contradicting evidence found | **9–11 / 11** (the first prompt version found 4) |
| Leading questions flagged | **5 / 5** (1 extra flag per run) |
| Invented quotes shown | **0** |
| Verifier stress test (375 quotes) | **60/60 invented** and **42/42 paraphrased** quotes rejected; exact and typo copies accepted ([details](eval/results/README.md)) |
| Cost per analysis | **8–9 calls · 17.5k–22.6k tokens · €0** |

**Holdout: 4 interviews unseen by the agent's prompts,** written by a different model (our local open-weight gpt-oss-20b) from our own generation prompt. 3 uncached Gemini runs, prompts unchanged:

| Metric (holdout) | Result |
|---|---|
| Leading questions flagged, rules + LLM | **8 / 8** in every run |
| Leading questions flagged, rules only | 6 / 8, 0 false alarms (the two misses are "Would **a** … be useful?"; we didn't patch the rules after seeing this) |
| Invented quotes shown | **0** |
| Evidence recall | *not reported yet:* the model-made labels were too noisy (two blind passes agreed on only 7 items), so a human labels them first |

**Versus one prompt on the same model** (untuned, 3 uncached runs, `eval/run_baseline.py`):

| | One prompt | Disconfirm |
|---|---|---|
| Labelled evidence found (in-sample) | 11–12 / 22 | **19–22 / 22** |
| Contradicting evidence found (in-sample) | 5 / 11 | **9–11 / 11** |
| Volunteered a verdict | 7 of 9 runs | never |
| Off-topic links | **0** | 8–13 |
| Cost | **1 call · ~3k tokens · 4–11 s** | 8–9 calls · 17.5k–22.6k tokens · 38–57 s |

One prompt is precise and cheap, but finds about half the evidence against the idea and suggests the verdict. On unseen interviews it also returned about half as many verified quotes.

> [!IMPORTANT]
> The first table is **in-sample**: the prompts were revised after inspecting misses on that same small, synthetic set, and one team wrote the interviews, the labels and the prompts. The holdout above covers leading questions; evidence recall on unseen data and the timed manual baseline are still to come (protocol in `submission/time-study/`). Up to 13 of 35 checked links went to a hypothesis our labels didn't assign; most of these sit where two hypotheses overlap.

## 🚀 Run it in 2 minutes

Requires Python 3.10+ and **one free model option**. **In the EU/EEA, UK or Switzerland, prefer Groq or Ollama:** Google's terms say only paid Gemini services may be used when making an app available to users there.


| Option | Cost | Setup |
|---|---|---|
| **Google Gemini free tier** (tested, default) | free tier | Create a key at aistudio.google.com and set `GEMINI_API_KEY`. Uses `gemini-3.5-flash-lite` |
| Groq free tier (tested: finds less contradicting evidence than Gemini) | free tier | Create a key at console.groq.com and set `GROQ_API_KEY` |
| Ollama, local (tested: lower recall than Gemini, ~5 min per run on a laptop, [results](eval/results/README.md)) | free, open-weight, offline | Install Ollama, then `ollama pull llama3.1:8b` |

```bash
git clone https://github.com/Blop77/Disconfirm.git && cd Disconfirm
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

**No install?** Try the [in-browser replay demo](https://blop77.github.io/Disconfirm/demo/): the full flow on a real recorded Gemini run, with no key needed.

In the app, click **Try the sample**, then **Approve hypotheses**, then **Use sample interviews**, then **Analyse**. You can also paste your own free key in the sidebar; it is kept only in your browser session.

<details>
<summary><b>Tests and evaluation</b></summary>

<br>

```bash
.venv/bin/pytest -q                                   # 36 offline tests (incl. full app runs), fake LLM, no key
```

```bash
.venv/bin/python -m eval.run_eval --provider gemini   # scores the agent against hand-written labels
```

`eval/run_eval.py` compares the agent's output on the synthetic interviews with `samples/shiftloop/gold.json` (22 labelled evidence items, 5 leading questions). It reports evidence found, the share with the right direction (supporting or contradicting), off-topic links, questions flagged, discarded quotes, calls and tokens. The label set is small and was written by the team with Claude Code, so treat it as a sanity check, not a benchmark.

</details>

<details>
<summary><b>Project layout</b></summary>

<br>

```
app.py                  Streamlit wizard (4 steps, 2 human checkpoints)
disconfirm/llm.py       free-provider client: usage counter, cache, JSON repair, retries on 429/503/timeouts
disconfirm/pipeline.py  draft → extract → map → next questions (each a testable function)
disconfirm/verify.py    deterministic quote verification + leading-question rules
disconfirm/report.py    Markdown decision log
samples/shiftloop/      SYNTHETIC demo project + gold labels
eval/                   evaluation script + every result file
tests/                  offline tests with a fake LLM
site/                   landing page (deployed to GitHub Pages)
docs/SUBMISSION.md      AI disclosure, time-saved report, human judgment, responsible AI
.claude/agents/         the team's hackathon subagents
```

</details>

## 🧱 Honest limits

- **It misses things.** Small free models overlook quotes, so skim your transcripts for anything critical.
- **A verified quote can still be out of context.** Every quote shows its line number so you can check it.
- **Five interviews aren't a market.** A thin-evidence warning appears below three interviewees.
- **English, `Speaker: text` format.** The leading-question rules are English-only. Label your own lines `Interviewer:`, or type the name you used in the app and it relabels them.
- **Real transcripts contain personal data.** Get consent, remove names, or use Ollama so nothing leaves your machine. Gemini's free tier may use your text to improve Google's products; uploaded interviews are never cached to disk by the app.

More detail: [Responsible AI](docs/SUBMISSION.md#responsible-ai) · [AI Disclosure Statement](docs/SUBMISSION.md#ai-disclosure-statement). Built with AI assistance (Claude Code), as declared there. All sample data is synthetic.

<br>

<p align="center">
  <img src="docs/assets/logo.svg" alt="" width="28"><br>
  <sub>Disconfirm · made for founders who'd rather know.</sub>
</p>

<p align="center"><sub>MIT licensed. See <a href="LICENSE">LICENSE</a>.</sub></p>
