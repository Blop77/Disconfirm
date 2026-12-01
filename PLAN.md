# PLAN — Disconfirm (customer-discovery evidence agent)

Deadline: **Thu Dec 18, 2026, 17:00 Paris time**. Internal target: **submitted by Wed Dec 17, 20:00 CET.**
Status: draft, waiting for your go-ahead (see "Open decisions" at the bottom).

## 1. MVP: primary flow and acceptance criteria

1. **Project setup.** The founder enters a one-line idea and target customer. The agent drafts 3–5 falsifiable hypotheses.
   - ✅ The founder can edit, delete or add hypotheses. **Checkpoint 1:** nothing proceeds until the founder clicks "Approve hypotheses".
2. **Ingest.** The founder uploads `.txt`, `.md` or `.vtt` transcripts or notes, or clicks "Load sample interviews" (5 synthetic interviews).
   - ✅ The app shows a file list, word counts and a token estimate *before* running.
3. **Extract.** For each transcript, the LLM returns JSON observations: `{quote, speaker, line_start, line_end, type: pain|behavior|workaround|willingness_to_pay|other}`.
   - ✅ **Code checks every quote verbatim** (fuzzy match ≥ 0.9) against the source. Failed quotes are dropped and counted ("2 unverifiable quotes removed").
   - ✅ Invalid JSON triggers a retry with a repair prompt (max 2), then a clear per-file error. The rest of the run continues.
4. **Interviewer-bias check.** The app flags the founder's own leading, hypothetical ("would you…") or pitching questions, with the line and a suggested rewrite.
5. **Map.** Each observation is labelled `supports | contradicts | irrelevant` for each hypothesis, with a one-sentence rationale.
   - ✅ The hypothesis card shows **contradicting evidence first**, then supporting, with counts and how many distinct interviewees.
   - ✅ A thin-evidence warning appears when fewer than 3 interviewees mention a hypothesis.
6. **Checkpoint 2: founder judgment.** For each card, the founder can flip or reject any mapping, and must pick a verdict (Validated / Invalidated / Need more data) **and write a rationale (required)**. The agent shows a "what would change your mind?" prompt and never pre-selects a verdict.
7. **Output.** An exportable Markdown decision log (hypotheses, evidence, overrides, verdicts, rationales) plus a next-interview guide aimed at the gaps.
8. **Run stats panel.** Wall-clock time, LLM calls, tokens in and out, and model or provider. This feeds the AI Disclosure Statement and the Time-Saved Report.

Empty, loading and error states: no files, a provider down or rate-limited (show the message and suggest switching provider), an over-long transcript (chunk it and warn).

## 2. Architecture

```
Streamlit UI (4 steps: Hypotheses → Interviews → Evidence board → Decision log)
        │
  pipeline/ (pure Python, testable)
   ├─ hypotheses.py   draft + validate
   ├─ extract.py      per-transcript extraction → JSON schema (pydantic)
   ├─ verify.py       verbatim quote check (rapidfuzz), dedupe
   ├─ bias.py         leading-question detector
   ├─ mapping.py      observation × hypothesis labels
   └─ report.py       decision log + next-interview guide (Markdown)
        │
  llm.py — one OpenAI-compatible client, provider chosen by env:
   • Groq free tier (default; Llama 3.3 70B or similar)
   • Google Gemini free tier (fallback)
   • Ollama local (open-weight, offline, no key needed)
   + usage counter + on-disk response cache (repeatable demo, fewer calls)
```

- **Stack:** Python 3.11, Streamlit, pydantic, rapidfuzz, `openai` SDK (used against OpenAI-compatible endpoints). No database: session state plus a Markdown/JSON export.
- **Free judge access:** deploy to Hugging Face Spaces or Streamlit Community Cloud (both free), using the team's free-tier key as a platform secret, plus a "bring your own free key" field and an Ollama mode in the README.
- **Frugality:** batch observations per hypothesis in the mapping step, send short system prompts, cache results, show tokens per run. Target: **≤ 25 calls and ≤ 60k tokens per 5-interview run** (to be measured and adjusted).
- Exact free-tier models and limits will be checked on the provider pages when we build. Nothing here is assumed to be free until verified.

## 3. Judging map

| Criterion (weight) | What in the demo or submission proves it | Status |
|---|---|---|
| Business value & time saved (25%) | Timed manual synthesis of the 5 sample interviews (baseline) vs agent run plus founder review. Time-Saved Report with the method. | todo |
| Human judgment by design (20%) | Approval gate on hypotheses, contradicting evidence first, mandatory verdict and rationale, override counts, bias flags on the founder's *own* questions | todo |
| Agent design & reliability (20%) | Schema validation, verbatim-quote verifier, retries, per-file error isolation, cache, unit tests on the pipeline | todo |
| Frugality & accessibility (15%) | Free tier plus offline Ollama, token and call counter, open-source repo, one-command run | todo |
| UX (10%) | A 4-step wizard, a sample-data button, a hallway test with 2 people outside the team | todo |
| Docs & responsible AI (10%) | README, architecture diagram, AI Disclosure (including AI-assisted building with Claude Code), Responsible AI section, known failure cases | todo |

## 4. Timeline (17 days)

| Dates | Phase | Exit criterion |
|---|---|---|
| **Dec 1–2** | Setup: repo, `llm.py` with 2 providers, verify free-tier limits, write the 5 synthetic interviews and 3 hypotheses | `python -m pipeline.extract sample/` prints verified quotes |
| **Dec 3–6** | **Vertical slice** (~35%): extract → verify → map → basic board → verdict → export, ugly UI | End-to-end run on the sample in the UI |
| **Dec 7–10** | Core quality: bias detector, retries and error states, cache, run stats, hypothesis drafting, tests | Runs on all 3 providers; tests pass |
| **Dec 11–12** | UX pass, next-interview guide, deploy to free hosting, **hallway test** with 2 founders or students, **timed manual baseline** | Deployed link works on a fresh browser |
| **Dec 13 (end of day)** | 🧊 **Feature freeze** (~72%) | Only fixes after this |
| **Dec 14–15** | Hardening: fresh-clone install test, Ollama test, edge cases, architecture diagram, docs and all 4 required sections | README steps verified from a clean clone |
| **Dec 16** | Record the ≤ 3-min video (with the checkpoint shown), upload to YouTube | Video link plays when logged out |
| **Dec 17** | Devpost page, final checks, **submit by 20:00 CET** | Submission confirmed |
| Dec 18 (until 17:00) | Buffer only | — |

Triage rule: if the vertical slice isn't working by **Dec 7**, cut the bias detector and hypothesis drafting (the founder types hypotheses manually) and protect the core loop.

## 5. Work split (adjust to the real team)

- **A, pipeline and LLM:** `llm.py`, extract, verify, mapping, tests.
- **B, UI and UX:** Streamlit wizard, evidence board, export, deploy.
- **C, content and evaluation:** synthetic interviews (with deliberately mixed and disconfirming evidence), manual baseline timing, hallway tests, Time-Saved Report.
- **D, docs and pitch:** architecture diagram, AI Disclosure, Human Judgment and Responsible AI sections, video script.
Shared interface, agreed on day 1: the pydantic models `Hypothesis`, `Observation`, `Mapping`, `Verdict`.

## 6. Demo script (≤ 3 min)
0:00 The problem: a founder with 5 interviews and a bias toward their own idea → 0:20 approve hypotheses (checkpoint 1) → 0:40 load interviews, run, see tokens and time → 1:10 evidence board with contradicting quotes first, click a quote to see its source line → 1:40 bias flag on a leading question → 2:00 the founder overrides a mapping and marks a favourite hypothesis *Invalidated* with a rationale (checkpoint 2) → 2:30 export the decision log and next-interview guide → 2:45 time saved (measured) and the free-model stack.

## 7. Risks
| Risk | Mitigation |
|---|---|
| Free-tier rate limits during judging | Cache, a second provider, BYO-key field, Ollama mode, recorded video |
| Small models invent quotes | Verbatim verifier drops them and shows the count |
| Time-saved claim not credible | Measure it: ≥ 2 people do the manual synthesis with a timer, and we report the method and the numbers we observe |
| Synthetic data looks fake | Write realistic, messy interviews with contradictions; label them clearly as synthetic |

## Open decisions (for you)
1. **Team:** the rules require a **team of 2–4 enrolled students**. Do you have teammates? (The work split assumes up to 4.)
2. **Idea:** go with Disconfirm, or pick another from IDEAS.md?
3. **Stack and hosting:** Python + Streamlit on Hugging Face Spaces (recommended), or something else (a Next.js app, or no-code such as n8n)?
4. **Location:** this was created in `~/Trade/hetic-founder-agent/`. Should it move to its own folder or git repo?
5. **Disclosure:** using Claude Code to build is allowed but **must be declared** in the AI Disclosure Statement. OK to plan for that?
