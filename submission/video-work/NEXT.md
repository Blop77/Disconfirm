# Demo video: status (2026-12-07)

## Done
- **`submission/disconfirm-demo.mp4`**: 2:55.6, 1920×1080 H.264, AAC audio (peaks −3.4 dB), with soft English subtitles embedded. A separate SRT sits next to it: `submission/disconfirm-demo.srt` (59 cues).
  - Built by the scheduled run on 2026-12-07 with `build_video.py`, from `drive_app.py` take9 and `record_site.py`.
  - The analysis is a **live, uncached Gemini free-tier run**, shown sped up 5× and labelled that way. The run used 9 calls and 17,811 tokens.
- **Scenes**, in order:
  - the landing hero, then checkpoint 1, then the gut call;
  - the live analysis, then the evidence board (31 verified quotes, 0 discarded);
  - the founder's leading questions;
  - the override: Sanjay line 12, a price quote linked under H2, set to Not relevant, and shown re-rendered as "IRRELEVANT";
  - the H3 verdict typed out, then the decision log ("changed my mind on 2 of 3", "1 of 39 links changed");
  - the next-interview guide, then the measured results with the in-sample caveat;
  - an end card with the repo, the live site, "synthetic / in-sample", and "Voiceover: AI voice by ElevenLabs".
- **Checked** on 2026-12-07:
  - Claude sampled frames every 6 s across the whole video, plus the s06 and end-card frames.
  - The user's local `openai/gpt-oss-20b` (LM Studio) checked the subtitles and captions against the script and the measured facts. It found no number mismatches, no time-saved claims, and no timing problems: every cue lasts 0.5–5 s with no overlaps.
- **AI Disclosure** (`docs/SUBMISSION.md`) now lists ElevenLabs and the local gpt-oss-20b review.

## Uploaded
- YouTube, Unlisted: https://youtu.be/PMNwBKJ6c2I. Uploaded 2026-12-07 by Claude via Claude in Chrome, with the user's go-ahead, as a 9.9 MB 1080p encode.

## Left for the user
- Watch it once with sound on YouTube.
- Put the link on the Devpost page.
- The video files aren't committed to git: the MP4 is 25 MB and the voiceover MP3s are excluded on purpose.

## Optional polish
- In s06 the cut jumps from the card still showing "Supports" straight to the grey "IRRELEVANT" re-render, so the click itself isn't seen. It's honest as it stands; a re-take could show the radio change live.
