# YouTube upload details: published as Unlisted on 2026-12-07, https://youtu.be/PMNwBKJ6c2I

**Title** (75 characters)
Disconfirm: see the evidence against your startup idea first (2:55 demo)

**Description**
Disconfirm is an AI agent for founders doing customer discovery. It reads your interview transcripts, pulls out quotes (each one checked against the transcript by code), and shows the evidence AGAINST your hypotheses first. Then it stops: you override any link and write every verdict yourself. The agent has no vote.

The five sample interviews in this demo are synthetic, written by our team with Claude Code. The analysis shown is a live run on Gemini's free tier, sped up.

Measured on that small synthetic set, in-sample (we tuned the prompts on it): 19–22 of 22 labelled evidence items found, 9–11 of 11 contradicting items, no quote needed rejecting, 8–9 model calls per run. Free models only: Gemini free tier, or Ollama fully offline (which finds fewer: 6–8 of 11 contradicting).

Code: https://github.com/Blop77/Disconfirm
Site: https://blop77.github.io/Disconfirm/
Try it, no install: https://blop77.github.io/Disconfirm/demo/ (replay of a real recorded run)

Built for the AI Agents for Founders Challenge (HETIC 2026). Voiceover: AI voice by ElevenLabs. Built with AI assistance (Claude Code), as declared in the repo.

**Settings**
- Visibility: Unlisted (anyone with the link, not searchable), which is usual for hackathon judges. Public also works.
- Audience: "No, it's not made for kids".
- AI use (YouTube's current question): **Yes**. YouTube says the question includes "realistic sounds … made with AI", and the voiceover is an AI voice. This adds a label.
- Subtitles: upload `submission/disconfirm-demo.srt` (English).

Draft written by the local gpt-oss-20b, then corrected by Claude: it had called the repo a "live demo" and the site "docs", and it left out that the founder writes every verdict.
