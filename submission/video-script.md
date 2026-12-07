# Disconfirm: demo video script

- **Length:** 10 scenes, 165 s of scene time (2:45). The voiceover is 405 words, about 2:42 at 150 wpm. ElevenLabs often reads a little faster, so expect 2:30 to 2:42. The hard limit is 3:00.
- **Format:** a real screen recording of the Streamlit app (`.venv/bin/streamlit run app.py`) and the live landing page (https://blop77.github.io/Disconfirm/), with a female ElevenLabs voiceover recorded per scene. `voiceover.json` holds the same text in TTS-ready form.
- **Language:** English.
- **Must show:** a complete run, including **checkpoint 2**, where the founder overrides a link and writes a verdict with a reason.

---

## Before you record (read this first)

1. **No secrets on screen.** Leave the sidebar field "Your free API key" empty, because the key comes from `.env`. Never show `.env`, a terminal holding a key, or a browser tab with AI Studio open.
2. **Run time must be honest.**
   - **Best option:** record an uncached run. Move `.cache/llm` aside before recording, then put it back. The board then shows a real "Analysis time" (38–57 s in our measured runs), and you speed up the progress bar in editing with the caption "Sped up · real free-tier run".
   - **If the run is replayed from cache:** the "Analysis time" metric reads **"cached"**. In that case, show the caption "Replayed from a recorded free-tier run" in scene s04.
3. **Do a dry run first, and choose your override.** On the dry run, open each hypothesis on the evidence board and find **one** link that is clearly on the wrong hypothesis. Most of these sit where H1 (time spent) and H2 (current way is painful) overlap, for example a price or staff-adoption quote linked to H1. That link is the one you mark "Not relevant" in s06. Prefer one inside the H3 expander, since s07 happens there, but H1 or H2 is fine too.
4. **Gut calls (s03):** choose **✅ Validated** for H1, H2 **and** H3.
5. **Verdicts:** save the verdicts for H1 and H2 before s07, using the texts below. Show them on screen with a quick cut, since every verdict has to be saved before "Continue to decision log →" is enabled. With these choices the decision log will read: *"The evidence changed the founder's mind on 2 of 3 hypotheses they called before seeing it (H1, H3)."* The s08 voiceover depends on that line.

   | Hyp. | Verdict radio | "Why?" text (type exactly) | "What would change your mind?" |
   |---|---|---|---|
   | H1 | 🔍 Need more data | `Split. Marco, Tom and Sanjay's managers lose hours every week, but Aicha spends about 20 minutes and Lea 15. It depends on team size and how fixed the hours are.` | `Five more owners with 10+ staff.` |
   | H2 | ✅ Validated | `Marco, Tom and Sanjay each had a swap get lost in the chat, with a real cost: a double-booked shift, a short kitchen, a payroll error. Aicha says the chat works fine for her.` | *(leave empty)* |
   | **H3** (on camera, s07) | **❌ Invalidated** | `Only Sanjay would pay, and he already stopped a paid scheduling app because staff didn't want to use it. Marco: "30 euros is a lot when my margin is four percent." Aicha won't add a subscription for something that already works.` | `Three owners still paying after a free trial.` |

   All the H3 quotes are real lines from the synthetic interviews: Marco line 16, Sanjay lines 11–12, Aicha line 13. Typing can be sped up in editing.
6. **Browser zoom:** 110–125%, so the quote cards and line numbers are readable at 1080p. Turn off notifications. Use a fresh session (sidebar **Start over**).
7. **Speed-ups:** they are fine for typing and waiting. Never cut in a way that hides a result.

---

## Scene by scene

### s01 · Hook: the problem (14 s)
**On screen:** the landing page hero at https://blop77.github.io/Disconfirm/, with the headline "Your interviews already said no. You just didn't hear it." Hold for 3 s while the hero animation settles, then scroll slowly to "Founders don't lack interviews. They lack the evidence they'd rather not see."
**Voiceover:**
> Founders interview customers to test their ideas. Then they reread the notes, and remember the quotes that agree with them. Disconfirm is built against that bias. It shows you the evidence against you first.

**Caption:** *Your interviews already said no.*

---

### s02 · Checkpoint 1: hypotheses (15 s)
**On screen:** the app at step 1, "What do you believe about your customers?"
1. Click **"📂 Try the sample"**. The idea, the customer and 3 hypotheses fill in.
2. Hover over the hypothesis table. H3 reads "Owners would pay 30 EUR per month for a tool that handles shift swaps."
3. Point the cursor at the info box "🧑‍⚖️ Checkpoint 1. Nothing is analysed until you approve these hypotheses."
4. Click **"Approve hypotheses →"**.

**Voiceover:**
> A sample startup, ShiftLoop: shift swaps for small restaurants. Its five interviews are synthetic, written by our team. Here are three hypotheses I could be wrong about. Nothing runs until I approve them. That's checkpoint one.

**Caption:** *Checkpoint 1 · you approve the hypotheses*

---

### s03 · Interviews, gut call, analyse (18 s)
**On screen:** step 2, "Add your interview notes or transcripts".
1. Click **"📂 Use sample interviews"**. The table of 5 interviews appears, with the caption "🧪 Sample data: these interviews are synthetic…" and the estimated cost line.
2. Scroll to "Before you see the evidence: your gut call". Pick **✅ Validated** on the H1, H2 and **H3** radios.
3. Show the sidebar: provider is Gemini, model `gemini-3.5-flash-lite`.
4. Click **"🔎 Analyse interviews"**. Show the progress bar, sped up in editing (see "Before you record", point 2).

**Voiceover:**
> I load the five interviews. Before seeing any evidence, I write down my gut call. I think all three are true, including H three: owners would pay thirty euros a month. That call locks once the analysis starts. Now I analyse, on Gemini's free tier.

**Caption:** *Synthetic interviews · Gemini free tier*

---

### s04 · Evidence board (20 s)
**On screen:** step 3, "Evidence board".
1. Hold on the 4 metrics: Verified quotes, Proposed evidence links, **Quotes discarded**, Analysis time.
2. Open the H3 expander. Contradicting cards (red bar, "CONTRADICTS" tag) sit above supporting ones (green).
3. Zoom in on one card's caption line, e.g. "01_marco_pizzeria · line 16 · …".
4. Hover over **"Quotes discarded"** so its tooltip shows: "The model quoted something that is not in your transcripts word-for-word, so it was dropped."

**Voiceover:**
> The evidence board. Contradicting evidence is always on top, in red. Each quote shows who said it and the line number. Code checks every quote word for word against the transcript. Line numbers come from code, not the model. Anything the model invented is dropped, and counted here.

**Caption:** *Every quote verified against its line* (if the run was cached: *Replayed from a recorded free-tier run*)

---

### s05 · The founder's own leading questions (15 s)
**On screen:** scroll down past the expanders to "🎙️ Your interview technique: N question(s) to rephrase". Highlight Marco's line 15 entry, "Would you pay 30 euros a month for it?", and its ↳ rewrite. Marco's line 13, "Wouldn't it be great if an app did all of that for you?", can also be visible.

**Voiceover:**
> It also checks my questions, not just the answers. I asked Marco: would you pay thirty euros a month for it? That's hypothetical. It gets polite answers, not evidence. Disconfirm flags it, and suggests a better question.

**Caption:** *Your own questions get checked too*

---

### s06 · Checkpoint 2, part 1: override a link (12 s)
**On screen:** scroll back up to the link you chose on the dry run. Click its **"⚪ Not relevant"** radio. The other radios are "🔴 Contradicts" and "🟢 Supports". The card turns grey, its tag changes to "IRRELEVANT", and the 🔴/🟢 counts in the expander title update.

**Voiceover:**
> Now checkpoint two. The agent can be wrong, so every link is mine to change. This quote isn't really about this hypothesis. One click: not relevant. The override is counted.

**Caption:** *Checkpoint 2 · you overrule the agent*

---

### s07 · Checkpoint 2, part 2: the verdict (22 s)
**On screen:** start with a 1 s cut showing the H1 and H2 expander titles with their verdicts already saved. Then, inside the H3 expander:
1. Show "🧑‍⚖️ **Checkpoint 2: your verdict.** The agent has no vote." and the caption "Your gut call before seeing the evidence: ✅ Validated". The Verdict radios start empty.
2. Optional, one beat: click **"Save verdict"** with no verdict, to show the error "Pick a verdict and explain it in at least a sentence."
3. Pick **❌ Invalidated**.
4. Type the H3 **"Why?"** text from the table above (speed up the typing).
5. Type the **"What would change your mind?"** text from the table.
6. Click **"Save verdict"**. The H3 title now ends in "❌ Invalidated".

**Voiceover:**
> For the verdict, nothing is preselected. The agent has no vote. My gut said H three was validated. But Marco says thirty euros is a lot on a four percent margin. Sanjay dropped a paid scheduling app because his staff wouldn't use it. So: invalidated. And I have to write why, or it won't save.

**Caption:** *The agent has no vote*

---

### s08 · Decision log and next-interview guide (17 s)
**On screen:**
1. Click **"Continue to decision log →"**.
2. Show the Summary table, with the columns "Gut call before evidence" and "Founder verdict". Highlight the line "The evidence changed the founder's mind on **2 of 3** hypotheses… (H1, H3)" and the line "The founder changed or rejected **1** of the agent's … proposed evidence links."
3. Click **"📝 Draft my next interview guide"**. The spinner reads "Writing questions about past behaviour…". Scroll to "## Next interview guide". If any question carries a ⚠️ "Possibly … consider rewording", show it.
4. Click **"⬇️ Download decision log (Markdown)"**.

**Voiceover:**
> The decision log keeps every verdict, my reasons, and the quotes behind them. It shows the evidence changed my mind on two of three hypotheses. The next interview guide is drafted by the agent, then checked by the same leading-question rules.

**Caption:** *Evidence changed my mind: 2 of 3*

---

### s09 · Under the hood: free, verified, measured (25 s)
**On screen:** the landing page section "Scored against labelled evidence. Caveats included." (the results bars), then "Zero paid credits. Runs offline if you need it to." (the provider cards). Optionally overlay the app sidebar's "This session's AI usage" metrics (LLM calls, Tokens).
**Overlay text (one line at a time, timed with the voiceover):**
- `Gemini free tier · 8–9 calls · 17.5k–22.6k tokens · €0`
- `Evidence found 19–22/22 · Contradicting 9–11/11 · Invented quotes shown 0`
- `Ollama llama3.1:8b, offline · Contradicting 6–8/11`
- `In-sample · 5 synthetic interviews · 3 runs`

**Voiceover:**
> Free models only: Gemini's free tier, eight or nine calls per run. On our five synthetic interviews, it found nineteen to twenty-two of twenty-two labelled items, and nine to eleven of eleven contradicting ones. Zero invented quotes shown. Ollama runs fully offline, but finds fewer: six to eight of those eleven. These numbers are in-sample. We tuned the prompts on this set.

**Caption:** *In-sample results · small synthetic set*

---

### s10 · Close (7 s)
**On screen:** the landing page closing section, "Go find out what your customers actually said.", with the "Run it free" and "View on GitHub" buttons. End card text: `github.com/Blop77/Disconfirm` · `blop77.github.io/Disconfirm`.

**Voiceover:**
> Disconfirm finds the evidence. You make the call. The code and the live site are linked below.

**Caption:** *github.com/Blop77/Disconfirm*

---

## Timing summary

| Scene | Target (s) | VO words | VO at 150 wpm (s) |
|---|---|---|---|
| s01 Hook | 14 | 34 | 13.6 |
| s02 Checkpoint 1 | 15 | 36 | 14.4 |
| s03 Interviews, gut call, analyse | 18 | 45 | 18.0 |
| s04 Evidence board | 20 | 48 | 19.2 |
| s05 Leading questions | 15 | 37 | 14.8 |
| s06 Override | 12 | 30 | 12.0 |
| s07 Verdict | 22 | 55 | 22.0 |
| s08 Decision log | 17 | 41 | 16.4 |
| s09 Under the hood | 25 | 62 | 24.8 |
| s10 Close | 7 | 17 | 6.8 |
| **Total** | **165 (2:45)** | **405** | **162 (2:42)** |

If the cut runs long, trim in this order: s09's last sentence becomes "These are in-sample numbers." Then drop "Line numbers come from code, not the model." from s04. Keep the in-sample caveat in every version.

## Rubric coverage

| Criterion (weight) | Where the video shows it |
|---|---|
| Business value & time saved (25%) | s01 problem, s04 board, s08 decision log. **No time-saved figure is spoken:** the timed baseline isn't measured yet. |
| Human judgment by design (20%) | s02 checkpoint 1, s03 gut call that locks, s06 override, s07 verdict with no preselection and a required reason, s08 "changed my mind 2 of 3" |
| Agent design & reliability (20%) | s04 verified quotes, line numbers from code, discarded count. s05 rule-based question check. s09 measured results with ranges over 3 runs. |
| Frugality & accessibility (15%) | s03 and s09: Gemini free tier, 8–9 calls, €0, Ollama offline |
| UX (10%) | the whole flow in a 4-step wizard. s08 one-click Markdown export. |
| Docs & responsible AI (10%) | synthetic data stated in s02 and on screen in s03. The in-sample caveat and Ollama's weaker recall are said aloud in s09. |
| Critical Thinking by Design award | s03 gut call, s04 contradicting evidence first, s05 the founder's own questions critiqued, s07 "the agent has no vote", s08 the evidence changed the founder's mind |

## Honesty checklist (verify on the final cut)

- [ ] The word "synthetic" is spoken (s02) and visible on screen (s03 caption in the app).
- [ ] No time-saved number, and no "hours to minutes", anywhere in the voiceover or captions.
- [ ] Every number is a measured range, always paired with "in-sample" and "synthetic".
- [ ] Ollama's lower recall is stated, not only its offline mode.
- [ ] If the analysis was replayed from cache, the s04 caption says so.
- [ ] No API key, `.env` or provider console on screen.
- [ ] No invented users. "I" in the voiceover is the founder role in the demo; no real person or company is named.
- [ ] "Open source" is not claimed: the repo has no LICENSE file. The script says "the code is linked below".
