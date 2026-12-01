# IDEAS — AI Agents for Founders Challenge (HETIC 2026)

Source: https://ai-agents-founders-hetic-26.devpost.com/ and /rules (read 2026-12-01 in the browser).

## Event checklist (facts from the event pages)

| Item | Detail |
|---|---|
| Deadline | **Dec 18, 2026, 5:00 PM Paris time (CET)**. Today is Dec 1, so about 17 days are left. |
| Judging / results | Dec 19 – Jan 8 / week of Jan 11, 2027 |
| Eligibility | Higher-education students, 18+, **teams of 2–4** (one team per person). Proof of enrollment is needed to win. |
| Mission | An agent that saves *measurable* time on one concrete founder task, with "a human firmly in charge of the decisions" |
| Hard requirements | (1) one clear business task, (2) **at least one human checkpoint** before any decision or external action, (3) shows reasoning or sources, (4) Equal Access AI Policy |
| Equal Access AI Policy | Runtime must use **free models only** (open-weight models or free API tiers). No paid credits. AI-assisted building is allowed **but must be declared**. No secrets in the repo, video or exports. Paid AI that isn't declared means disqualification. |
| Originality | Built during the submission period (from Nov 16). Pre-existing libraries and templates are allowed if declared. |
| Data | No third-party personal data without a legal basis. "Synthetic or public data is strongly recommended." |
| Deliverables | English project page; **video of 3 min or less** (YouTube/Vimeo) showing a full run *including the checkpoint*; a way for judges to test for free; public repo with install steps; architecture diagram; **AI Disclosure Statement** (every model and tool, its role, plan, tokens or calls per run); **Time-Saved Report**; **Human Judgment section**; **Responsible AI section** |
| Prizes | Grand €600 · Runner-up €250 · **Critical Thinking by Design Award €150** (a team can win only one prize) |

### Judging weights → what each one means for us
| Criterion | Weight | What wins points |
|---|---|---|
| Business value & time saved | 25% | A real, frequent founder task plus a **measured** before/after time |
| Human judgment by design | 20% | The agent makes the founder think harder, not less |
| Agent design & reliability | 20% | Reproducible, validated outputs, graceful errors |
| Frugality & accessibility | 15% | Free models, low token use, anyone can run it, including fully offline |
| User experience | 10% | A founder can use it alone |
| Docs & responsible AI | 10% | Honest limits, bias and failure cases |

Human judgment (20%) and the Critical Thinking award both reward the same design choice, so the idea should put critical thinking at its core instead of adding a checkpoint as an afterthought.

---

## Candidate ideas

### 1. Disconfirm: customer-discovery evidence agent ⭐ recommended
**Task:** turning a stack of customer interview notes or transcripts into validated or invalidated hypotheses.
**Flow:** The founder writes their hypotheses, or the agent drafts them from a one-line idea. **Checkpoint 1:** the founder edits and approves them. The founder uploads transcripts. The agent extracts atomic observations, each with a **verbatim quote** and line reference that code checks against the source. It maps each observation as *supporting* or *contradicting* a hypothesis and **shows contradicting evidence first**. It also flags the founder's own leading or hypothetical questions in the interviews (interviewer bias). **Checkpoint 2:** for each hypothesis, the founder accepts or rejects the evidence links and gives the verdict (validated / invalidated / need more data) with a written rationale. The agent never gives the verdict. Output: a decision log plus a next-interview script aimed at the gaps.
**Why it fits:** synthesis is a real, frequent, slow task (often hours per batch of interviews), so we can time it. Confirmation bias is *the* classic founder failure, and an agent built to surface disconfirming evidence is a strong human-judgment story. It needs no web scraping, so the demo stays reliable, and synthetic transcripts satisfy the data rule.
**Risks:** quote extraction quality on small free models, which a verbatim-match validator mitigates. The demo needs good synthetic transcripts.

### 2. Competitor radar
**Task:** a competitor scan. The founder gives a market. The agent searches with a free engine, builds a sourced comparison matrix, and the founder approves the competitor list before the deep dive.
**Pros:** clear time saving, sources are natural.
**Cons:** a crowded idea that many teams will build. Free web search and scraping is flaky and rate-limited, which hurts reliability. The human-judgment angle is weak (approving a list).

### 3. VC stress-test (investor prep)
**Task:** pitch Q&A prep. The founder uploads a deck or one-pager. The agent plays a skeptical investor, flags unsupported claims, and asks the 10 hardest questions. The founder answers and the agent critiques the answers.
**Pros:** a very strong critical-thinking story, fun to demo.
**Cons:** the time saved is hard to measure credibly (it replaces mock sessions with mentors). Its output is opinion, so it's harder to ground in sources.

### 4. Riskiest-assumption mapper
**Task:** idea → list of assumptions → ranking by risk × uncertainty → cheapest test for each. The founder ranks them and the agent proposes experiments.
**Pros:** cheap, simple, reliable.
**Cons:** thin. The time saved is small, and it overlaps with generic chat prompts, so it doesn't stand out.

### 5. Lead list + outreach drafts
**Cons:** this processes third-party personal data, which conflicts with the rules' data clause, and outreach is an "external action". **Rejected.**

## Comparison

| | Founder pain | Time saved measurable | Human judgment | Reliability on free models | Distinctiveness | Demo risk |
|---|---|---|---|---|---|---|
| **1 Disconfirm** | High | **Yes** (manual vs agent synthesis) | **Very strong** | Good (grounded in uploaded text) | High | Low |
| 2 Competitor radar | High | Yes | Weak | Low (web) | Low | High |
| 3 VC stress-test | Medium | Weak | Strong | Medium | Medium | Medium |
| 4 Assumption mapper | Medium | Weak | Medium | High | Low | Low |
| 5 Leads | High | Yes | Weak | Medium | Low | Rule risk |

This is a guide for discussion, not a prediction of winning.

## Recommendation: **Disconfirm**

> For **early-stage founders doing customer discovery** who need to **turn interviews into honest go/no-go decisions on their hypotheses**, **Disconfirm** cuts **hours of manual synthesis to minutes** by **extracting verified quotes, mapping them for and against each hypothesis with disconfirming evidence shown first, and leaving every verdict to the founder.**

It covers all six criteria at once: a measurable task (25%), anti-confirmation-bias design and verdicts only the founder can give (20%, plus the Critical Thinking award), quote validation and schema checks (20%), free models plus an offline Ollama mode (15%), a guided 4-step UI (10%), and honest limits (10%). Idea 3's "skeptical investor" behavior can become a small stretch feature: a "devil's advocate" button on a hypothesis card.

**Smallest demo that proves it:** a sample of 5 synthetic interviews for a fictional startup, 3 hypotheses, one run, a founder who overrides one agent mapping and marks one hypothesis *invalidated* despite liking it, then the exported decision log, with the timer showing agent time against the measured manual baseline.

**Likely deferrals:** audio transcription, multi-user projects, CRM or Notion export, web search, a polished landing page.
