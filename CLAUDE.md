# CLAUDE.md: Disconfirm project context

Read this first. It tells you what has been built, what is still open, the decisions already made, and **when to run which subagent**. Keep it up to date: add a line to the log at the end of every session that changes the project.

## The project in one paragraph

**Disconfirm** is our entry for the **AI Agents for Founders Challenge, HETIC 2026** (Devpost: https://ai-agents-founders-hetic-26.devpost.com/). It is a customer-discovery agent. A founder writes hypotheses (**checkpoint 1**: the founder approves them) and uploads interview transcripts. The agent extracts quotes, and **code verifies each one word-for-word** against the transcript. It maps quotes as supporting or contradicting each hypothesis, with **contradicting evidence shown first**, and flags the founder's own leading questions. The **founder then overrides links and writes every verdict with a reason** (**checkpoint 2**; the agent never proposes a verdict). Output: a Markdown decision log and a next-interview guide.

- Repo: https://github.com/Blop77/Disconfirm (public, `main` branch)
- Live landing page: https://blop77.github.io/Disconfirm/ (GitHub Pages, deployed by `.github/workflows/pages.yml` on pushes that touch `site/`)
- Event facts and rubric: `HACKATHON_BRIEF.md`. Idea selection: `IDEAS.md`. Original build plan and timeline: `PLAN.md`.

## Hard rules from the event (breaking these risks disqualification)

- **Deadline: Thu 2026-12-18, 17:00 Paris time.** Internal target: submitted by Wed 2026-12-17, 20:00.
- **Runtime models must be free**: open-weight models or free API tiers only. **Never add OpenAI, xAI/Grok or any other paid API** as a runtime provider, even if a key is available.
- **AI-assisted building must be declared.** Claude Code is declared in `docs/SUBMISSION.md`; add any other tool the team uses.
- **No secrets** in the repo, video or exports. `.env` is gitignored. Never print or commit key values.
- At least one human checkpoint, shown in the ≤3-minute demo video.
- **Synthetic or public data only**: the sample interviews are synthetic and must stay labelled as such everywhere.

## Honesty rules we follow (judges reward this; don't break it)

- Never present unmeasured numbers. Anything not measured stays `[TODO]` in `docs/SUBMISSION.md`.
- Evaluation numbers are **in-sample** (prompts were tuned on the same set). Always quote them with that caveat.
- Never invent users, testimonials, logos, adoption or time savings.

## Current state (as of 2026-12-06)

**Built and working**
- `app.py`: Streamlit 4-step wizard with both checkpoints, a dark/ember theme (`.streamlit/config.toml`) and CSS animations that respect reduced motion.
- `disconfirm/`
  - `llm.py`: OpenAI-compatible client for Gemini, Groq and Ollama, with a usage counter, disk cache in `.cache/llm`, JSON repair, and retries on 429, 503 and timeouts.
  - `pipeline.py`: the agent steps.
  - `verify.py`: verbatim quote check and rule-based leading-question detector.
  - `report.py`: the decision log.
- `samples/shiftloop/`: 5 synthetic interviews plus `gold.json` labels (22 evidence items, 5 leading questions).
- `eval/run_eval.py` plus every result in `eval/results/` (see its README for each prompt version).
- `tests/test_pipeline.py` (20 tests) and `tests/test_app.py` (3 tests, including a full `AppTest` run of the wizard): 23 tests in all, offline, fake LLM, all passing.
- Optional **gut-call** step before analysis (locked afterwards); the decision log reports whether the evidence changed the founder's mind.
- Disk cache is used for the synthetic sample only. Uploaded interviews are never cached, and neither is a drafted-hypotheses call once the founder has edited the sample idea or customer. Backoff shows a "retrying" toast. The give-up message only mentions the cache when caching is on.
- `site/index.html`: static landing page, no GSAP (plain CSS plus a little vanilla JS for the quote override, the scroll-driven steps preview and the mobile menu). Also `docs/assets/`: banner, logo, social card, screenshots.
- `tools/check-site-overlap.js`: browser layout check, described below.
- `.claude/agents/`: the team's 8 hackathon subagents.

**Measured (Gemini free tier, `gemini-3.5-flash-lite`, 3 uncached runs, synthetic set, in-sample)**
- Labelled evidence found: 19–22/22, all in the right direction.
- Contradicting evidence found: 9–11/11.
- Leading questions flagged: 5/5. Invented quotes shown: 0.
- Cost per analysis: 8–9 calls, 17.5k–22.6k tokens.
- Off-topic links: up to 8–13 of 28–35 judged links; most are H1/H2 overlap.

**Measured (Ollama `llama3.1:8b`, local, 3 uncached runs, 2026-12-06):** evidence 16–18/22, contradicting 6–8/11, leading 5/5 (13–14 flags), 0 invented quotes, 8 calls, 13.8k–15.7k tokens, 257–313 s on an M5 Pro. Works offline, but weaker on contradicting evidence.

**Not done yet (priority order)**
1. **Timed manual baseline**: decided on 2026-12-09 to report it as **not measured** (no study with real people). The protocol stays in `submission/time-study/`. If people do run it before the deadline, replace "not measured" everywhere with the real table.
2. **Holdout set**: 3–4 interviews written and labelled by a teammate who hasn't seen the prompts. Report the results separately from the in-sample numbers.
3. Groq evaluated on 2026-12-08 (see the log); Ollama too. Results are in `eval/results/README.md`.
4. **Free hosted demo for judges.** Only the landing page is hosted, not the Streamlit app. Options: a Hugging Face Space or Streamlit Community Cloud with a pre-warmed sample cache, labelled "replayed run". Uploads are already kept off the disk cache.
   - ⚠️ **Don't host it on the free Gemini key.** Gemini's terms (checked 2026-12-06) say: "You may use only Paid Services when making API Clients available to users in the European Economic Area, Switzerland, or the United Kingdom." The judges are at a Paris school. Use a Groq key for the hosted app, or serve only the replayed sample run.
5. **Submission writeup** (pitch-writer): the Devpost page is still to write. **Demo video: done** (`submission/disconfirm-demo.mp4`, 2:55); uploaded to YouTube as Unlisted on 2026-12-07: https://youtu.be/PMNwBKJ6c2I. See `submission/video-work/NEXT.md`.
6. `docs/SUBMISSION.md` TODOs: AI tools, code review and provider limits were filled on 2026-12-08. Only the time-study numbers remain. Re-check provider limits on submission day.
7. **Upload `docs/assets/social-preview.png`** in repo Settings → General → Social preview. There's no API for it, so a human has to do it.
8. Smaller items flagged by demo-tester:
   - Refreshing the browser resets the wizard.

## Decisions already made (don't re-litigate without a reason)

- **Stack:** Python 3.12 venv in `.venv`, with Streamlit, pydantic, rapidfuzz and the `openai` SDK pointed at OpenAI-compatible endpoints. There's no database.
- **Default provider is Gemini.** The model is pinned to `gemini-3.5-flash-lite`: on 2026-12-01, `gemini-2.5-flash` returned 404 on our free key, and the larger models returned 503 or timed out. The app prefers Gemini when several keys are set.
- **Line numbers come from code, never the model.** Quotes not found verbatim are dropped and counted.
- **The agent never suggests a verdict.** A verdict without a written rationale can't be saved.
- **Stop tuning prompts on `samples/shiftloop/`**: it is our test set, and more tuning would overfit. Use the holdout set for any further prompt work.
- **Design system:** background `#0B0B0F`, surface `#15151C`, border `#26262F`, text `#EDEDF2`, muted `#9A9AA8`. Ember `#FF5A47` means contradicts or primary; green `#3DD68C` means supports. Fonts: Inter, plus Instrument Serif italic for accent words.
  - **Landing page (since 2026-12-06):** ember means only "against" there; the primary button is off-white. Headlines are Instrument Serif roman (no italic), with the second sentence in secondary grey. JetBrains Mono is used only for line citations (`L16`) and figures. No eyebrows, glows, grain or looping motion.
- **Git:** commit straight to `main` on top of the remote (never force-push). Each teammate commits under their own repo-local identity with their GitHub noreply email. Ishaan's commits end with the `Co-Authored-By` line; Faaz's (Faaz Khan Mohammad, `233754959+faazkhn@users.noreply.github.com`) have no trailer.

## Gotchas we hit

- **Streamlit does not reload imported modules.** After editing anything in `disconfirm/`, restart the server (`lsof -ti tcp:8501 -sTCP:LISTEN | xargs kill`). Otherwise the app silently runs old prompts.
- **The LLM cache replays answers.** "Analysis time: cached" means 0 new tokens. Use `--no-cache` for real measurements.
- **Grok ≠ Groq.** `GROQ_API_KEY` must be a Groq key (console.groq.com). A Grok/xAI key there gives a 401 and isn't allowed at runtime anyway.
- **Headless Chrome with `--virtual-time-budget`** never fires `IntersectionObserver`, so the steps preview looks broken there. Test it in real time (a CDP script) instead.
- **Animations in the in-app browser pane** run on a slow clock, so screenshots can catch mid-animation frames. Settle them (see the overlap tool) before judging layout.
- **GitHub README SVGs** render via `<img>`: CSS animations play, but web fonts don't load and nothing can loop to blank. The banner plays once and holds.
- **Rendering PNGs on this Mac:** `qlmanage` crops and zooms SVGs incorrectly. AppKit (`NSImage` → `NSBitmapImageRep`) via a small Swift script renders exact sizes.

## How to run and check things

```bash
.venv/bin/streamlit run app.py
```

```bash
.venv/bin/pytest -q
```

```bash
.venv/bin/python -m eval.run_eval --provider gemini --no-cache
```

```bash
.venv/bin/python -m eval.run_eval --rules-only
```

- **Site layout check:** serve `site/` locally, open the page at 375, 768, 1024, 1280 and 1440 px wide, and run `tools/check-site-overlap.js` in the page. The expected result is `overlapCount: 0` and `horizontalOverflow: 0`.

## When to run which subagent (`.claude/agents/`)

Subagents only run when someone invokes them; nothing runs them automatically. **Claude: follow this table without being asked.**

| After you… | Run | What it checks |
|---|---|---|
| change `site/` | `tools/check-site-overlap.js` at 5 widths, plus a visual look | overlaps, horizontal scroll, broken animation states |
| change `app.py` or `disconfirm/` | `pytest`, a server restart, then **demo-tester** | demo path, edge cases, error messages, secrets |
| change prompts | `eval.run_eval --no-cache` ×3, then update `eval/results/README.md` | recall, contradicting recall, off-topic links |
| change the UI noticeably | **frontend-polisher**, then re-run the checks above | consistency, states, reduced motion |
| reach a milestone (feature freeze, pre-video, pre-submit) | **judge-simulator** | rubric score and the top 5 fixes |
| write submission material (final stretch) | **pitch-writer**, using measured numbers only | Devpost page, video script, pitch |
| do bulk text work (review vs a source, fact/number checks, summaries, drafts) | the user's **local model** via the `local-model` skill (`~/.claude/skills/local-model/`) | saves Claude usage; verify its findings and report what it did |

Brief every subagent with: the files it may touch, the files it must not touch (`.env`, git, `hackathon-agents/`), and that it must report the commands it ran and their real output. Review its diff before committing. Agents haven't committed anything themselves.

Previous runs: judge-simulator (2026-12-01) scored about 6.1/10, with a plausible 7.5–8 once the TODOs are filled honestly. demo-tester (2026-12-01) found and fixed a provider/model mismatch bug. frontend-polisher (2026-12-01) restyled the app.

## Session log

- **2026-12-01**
  - **Setup:** read the event rules. Picked Disconfirm over 4 other ideas (`IDEAS.md`) and wrote `PLAN.md`. Moved the project out of `~/Trade` into its own repo.
  - **Build:** built the pipeline, the quote verifier, the app, the synthetic sample with gold labels, the eval script and the tests.
  - **Agent reviews:** ran judge-simulator and demo-tester and fixed what they found.
  - **First real eval on Gemini:**
    - Contradicting recall was 4/11. Rewrote the prompts, bringing it to 9–11/11 (v2).
    - v2 linked far too much (89 links from 32 quotes), so v3 added a "stay on topic" rule.
    - Added retries on 503 and timeouts, with a regression test.
  - **Site and repo page:** added the GSAP landing page and GitHub Pages deploy. Restyled the app (frontend-polisher). Redesigned the repo page: logo, social card, screenshots, description, topics.
  - **Overlap fix:** fixed overlapping stance labels on the site, made overridden quotes move columns, and added `tools/check-site-overlap.js`.
  - **This file:** added `CLAUDE.md` so future sessions know the state and when to run subagents.
- **2026-12-06**
  - Added the gut-call step (before evidence, locked after; the decision log reports whether the founder's mind changed).
  - Uploaded interviews no longer hit the disk cache; the retry backoff shows a toast; added `tests/test_app.py` (full wizard via `AppTest`).
  - Filled the Gemini/Groq data-use terms in `docs/SUBMISSION.md`. Found the Gemini EEA clause that rules out hosting the demo on the free Gemini key.
  - Evaluated Ollama `llama3.1:8b` (3 runs). Results are in `eval/results/README.md`.
  - Redesigned `site/` (unslop and impeccable passes): transcript-excerpt hero, Gemini-vs-Ollama results table, flat logo, GSAP removed. Overlap check: 0 overlaps and 0 overflow at 500 (headless minimum), 768, 1024, 1280 and 1440.
  - Review (Ishaan + Claude) of the 6 commits above: 19/19 tests passed, the Ollama table matches its raw files, the Gemini EEA quote is verbatim on the live terms page, and the site has 0 overlaps and 0 overflow at 375/768/1024/1280/1440 with every site quote verbatim at the right line. Fixed three leaks: a drafted real idea could hit the disk cache; the give-up message promised caching for uploads; and (found by demo-tester) uploads followed by "Try the sample" were cached because the sample flag went stale. Caching now checks the loaded content (`is_untouched_sample()`), not the flag. Added 4 regression tests (23 total). **Open: Faaz should list any AI tools he used (e.g. for the "unslop/impeccable" passes) in the AI Disclosure.**
- **2026-12-07**
  - **Demo video built** by the scheduled run:
    - Script by pitch-writer; female ElevenLabs voiceover (voice "Harper Lawson").
    - Recorded with Playwright and headless Chromium at 1080p; the analysis is a live Gemini free-tier run, sped up and labelled.
    - Edited with ffmpeg: captions, soft subtitles, and an end card with the links and the ElevenLabs credit.
    - The run hit the 5-hour usage limit right after exporting, so the final review and the docs were finished in Ishaan's session.
  - **Review:**
    - Claude sampled frames across the whole cut. The s06 override ends on the grey "IRRELEVANT" re-render.
    - The user's local `openai/gpt-oss-20b` in LM Studio checked the subtitles and captions against the script and the measured facts, and found no issues.
  - **AI Disclosure** now lists ElevenLabs (video voiceover) and the local gpt-oss-20b (subtitle review).
  - **Local models on this Mac:** LM Studio serves `openai/gpt-oss-20b` at `localhost:1234` (OpenAI-compatible). Ollama has `gemma4` downloaded but isn't on `PATH`. The user wants local models used for help where they fit, such as text review, to save Claude usage.
  - **Uploaded to YouTube (Unlisted):** https://youtu.be/PMNwBKJ6c2I
    - Uploaded by Claude through Claude in Chrome.
    - The extension can only send files under 10.4 MB, so a 9.9 MB 1080p two-pass encode was uploaded (`submission/Disconfirm-demo-HETIC-2026.mp4`, gitignored). A frame comparison showed it indistinguishable from the 25 MB master.
    - Settings:
      - title and description from `submission/youtube.md`;
      - not made for kids;
      - YouTube's "AI use" question answered **Yes** (the voiceover is an AI voice);
      - language English (US);
      - English subtitles uploaded from the `.srt`.
    - The link was checked while signed out: oEmbed and the watch page both return 200.
  - **Devpost entry filled (draft, NOT submitted):** project 1329072 "Disconfirm", team Ishaan Singh, Akanksha Singh and Faaz Khan Mohammad.
    - Filled: elevator pitch, 3:2 thumbnail, story (`submission/devpost.md`, written by pitch-writer, fact-checked by the local gpt-oss-20b and Claude), 8 Built-with tags, 2 "Try it out" links and the YouTube video.
    - Gallery: 10 captioned images, with the architecture diagram (`docs/assets/architecture.svg`/`.png`) first; the rest are 1080p frames from the raw takes (`docs/assets/gallery/`).
    - Waiting on: ticking the Terms box and clicking Submit (the user's call), and the **Time-Saved measurement**, which is PENDING on the page.
- **2026-12-08: push toward a 10/10**
  - **MIT LICENSE** added, naming all three teammates.
  - **Zero-install replay demo** at `site/demo/`, live at /Disconfirm/demo/ once pushed. Built by hackathon-builder, checked by Claude.
    - It replays `site/demo/run.json`, a real uncached Gemini free-tier run recorded with `tools/record_demo_run.py` (9 calls, 18.8k tokens, 98 s including 8 retries).
    - It covers the full flow: both checkpoints, overrides, required reasons, and a downloadable decision log with the `report.py` structure.
    - The page says no AI runs in the browser.
  - **Holdout:** `eval/make_holdout.py` and `samples/holdout/`.
    - The local gpt-oss-20b wrote 4 unseen interviews; two blind local labelling passes followed.
    - Leading-question gold is 8/8 agreed. Evidence labels are too noisy (Jaccard 0.16), so they're **not reported**, and human labels are pending (`samples/holdout/LABELLING.md`).
    - Gemini, 3 uncached runs: leading questions 8/8 every run. Rules alone: 6/8, 0 false alarms, misses on "Would a … be useful?" (rules deliberately **not** patched). 0 invented quotes.
    - `eval/run_eval.py --sample holdout` was added.
  - **Time-study kit:** `submission/time-study/` (counterbalanced protocol, `results.csv`) plus `tools/time_study.py`, which turns the CSV into the Time-Saved table.
  - **Docs updated:** README, SUBMISSION.md and `submission/devpost.md`. The local model's fact-check of the new story found nothing unsupported.
  - **Open:**
    - the time study (people);
    - human holdout labels;
    - Faaz's AI-tools line;
    - pushing to GitHub;
    - updating the Devpost draft with the new story;
    - Submit.
  - **Judge-simulator (2026-12-08):** about 7.4/10 if submitted as-is; 8.0–8.2 with the time study and the AI-tools line done. It found **gaps in the AI disclosure**: the local model's holdout and labelling work, and Claude in Chrome, were not listed. These are fixed, along with all the doc inconsistencies (commit a0c2080).
  - **Local-model work, same day:**
    - **3-pass majority holdout labels:** agreement was still too low (pairwise Jaccard 0.08–0.42, 1/15 unanimous), with some labels plainly wrong. Conclusion: gpt-oss-20b is **not a reliable evidence annotator**. Holdout evidence recall waits for human labels; the attempt is kept in `samples/holdout/gold-3pass-majority.json`.
    - **Set C, long interviews:** `samples/long/`, 3 × 1.5–2.2k words, written by the local model.
      - Gemini handled it in 34 s, 7 calls, 23.2k tokens, 0 invented quotes, 0 errors.
      - 18 leading flags, not scored.
      - Added to the time study as a time-only set. `tools/time_study.py` now handles empty recall.
- **2026-12-08 (later): TODOs filled**
  - Pushed; the replay demo is live. Devpost draft updated with the new story and the demo link (not submitted).
  - Provider check: Gemini 3.5 Flash-Lite free tier is 15 RPM / 250K TPM / 500 RPD, and a live call worked. **Groq retired `llama-3.3-70b-versatile` on 2026-08-16**, so the Groq default is now `openai/gpt-oss-120b` (free plan 30 RPM / 1K RPD / 8K TPM / 200K TPD; not tested, no valid Groq key).
  - The user confirmed: no other AI tools were used by the team, and the team reviewed all AI-written code.
  - The local gpt-oss-20b fact-checked the new section (one false alarm, nothing wrong). Only the time study remains open.
- **2026-12-08: judge-simulator rerun and fixes**
  - Score: about 7.2/10 as-is (a stricter panel than this morning's 7.4). Projected 7.6–7.8 with an honest time study; 8.0–8.2 also needs human holdout labels, a Groq eval and a single-prompt baseline.
  - Fixed:
    - the AI disclosure now lists gpt-oss-20b's long interviews and 3-pass labelling;
    - the docs say the verifier also accepts ≥90% near-exact matches on one line;
    - the demo's "changed on 2 of 3" is labelled scripted;
    - the "0 invented quotes" claim became "no quote needed rejecting in any recorded run";
    - "written by our team with Claude Code";
    - site holdout line and calls row; the README `#-run-it-in-2-minutes` anchor in 3 links;
    - the time study bans the replay demo and scores Set B only against human labels.
  - Site check: 0 overlaps and 0 overflow at 375/768/1024/1280/1440. Added a `site` entry to `.claude/launch.json`.
  - Still open: the video voiceover says "written by our team" (the disclosure covers it); the YouTube description needs the same edit as `submission/youtube.md`.
- **2026-12-08: single-prompt baseline** (`eval/run_baseline.py`; one untuned prompt on the same Gemini model; 3 uncached runs per set; `eval/results/baseline-*`)
  - In-sample: evidence 11–12/22, contradicting 5/11 (Disconfirm 19–22, 9–11); 0 off-topic links; 1 call, about 3k tokens, 4–11 s.
  - Unseen sets: about half as many verified quotes (holdout 13–15 vs 28; long 12–17 vs 26).
  - In all 9 runs: 0 invented quotes and 0 wrong line numbers (it was given numbered lines).
  - It volunteered a judgment on a hypothesis in 7 of 9 runs, counted by hand from the notes. Once it offered the interviewer's own question as evidence.
  - Written up in eval/results/README.md, the README, SUBMISSION.md and a new "Why not just ask a chatbot?" section in the Devpost story. Other tools are described, not tested.
- **2026-12-08: Groq evaluated** (a valid `gsk_` key is in `.env` now)
  - The first run failed 3 of 8 steps on the 8K tokens/min cap. Fixed:
    - the client honours `retry-after` with up to 5 attempts;
    - Groq's gpt-oss runs at `reasoning_effort: low`;
    - 2 new tests, 25 in total.
  - 3 runs after the fix: evidence 14–20/22, **contradicting 5–9/11** (weaker than Gemini), leading 5/5, 0 invented, 8 calls, 19.7k–21.2k tokens, 96–108 s, 0 errors.
  - Docs, site card ("Tested · 3 runs") and the Devpost story are updated. Site check: 0 overlaps and 0 overflow at 5 widths.
  - demo-tester wasn't run for this llm.py retry change; covered by unit tests.
- **2026-12-08: checkpoint 2 and polish**
  - **Founder adds evidence the agent missed:** available in the app and the replay demo. Interviewer, speaker-only, empty and duplicate lines are refused. The decision log counts and marks additions, and additions are not counted as overrides.
  - The verdict reason now needs at least 6 words.
  - **Interviewer-name setting:** relabels the founder's own name, and a first name matches a full name. The app warns when no interviewer lines are found.
  - "Analyse again" now needs a confirmation tick once there are overrides, additions or verdicts.
  - demo-tester found and fixed 3 bugs (the log overcounted additions after "Not relevant", a stale warning, speaker-only lines). 35 tests.
  - **Set D:** `samples/long_d/`, 3 long interviews (5,229 words) by gpt-oss-20b, written as plain text because JSON kept breaking. It pairs with Set C to counterbalance long transcripts in the time study. The Set C/D READMEs no longer claim model labels.
  - YouTube description updated (Claude Code credit, demo link); GitHub social preview uploaded and verified byte-identical.
  - The time-study README has an example row; `results.csv` stays header-only until real testers fill it.
- **2026-12-08: final judge run and verifier stress test**
  - judge-simulator scored **7.5/10** as-is, about 8.2 with the time study and human holdout labels.
  - Fixed stale numbers: 36 tests, 16 eval runs incl. Groq, TODO wording matches the protocol, no unmeasured "hours" claim.
  - `eval/verifier_stress.py` (375 quotes from real lines; paraphrases and inventions by gpt-oss-20b): 60/60 invented and 42/42 paraphrased quotes rejected; exact and typo copies accepted; 0 accepted quotes show non-transcript text.
  - It found that near-copies flipping a negation passed the fuzzy match (12/12). `verify.py` now checks negation parity on the aligned span (12/12 rejected), with a regression test.
  - Gemini regression run after the fix: 22/22, 11/11, 0 discarded.
  - The reading-load proxy was skipped on purpose (it could read as a time claim).
- **2026-12-09: SUBMITTED on Devpost** (by Ishaan). Status "SUBMITTED, 5/5 steps", and the edit page still opens.
  - The story still contains the Time-Saved **PENDING** line ("will be added before the deadline").
  - Before the deadline (Thu 2026-12-18 17:00 Paris): run the human holdout labels and the time study, then update the story. If the study doesn't happen, replace PENDING with an honest "not measured" statement.
  - Re-check provider limits on the final day.
- **2026-12-09: time saving reported as "not measured"** (the user's decision)
  - The PENDING and TODO lines were replaced in devpost.md, SUBMISSION.md and the site caveat. There is no time-saving claim, and the protocol is described as designed, not run.
  - Site: 0 overlaps and 0 overflow at 5 widths. The local model found no remaining implied claim.
  - The submitted Devpost story is updated from commit f05e30b. Verified on the public page https://devpost.com/software/disconfirm: no PENDING, "not measured" shown, entry still SUBMITTED.

