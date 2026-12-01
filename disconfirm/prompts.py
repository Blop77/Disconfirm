"""Prompts. They are short on purpose: fewer tokens per run on free tiers."""

DRAFT_HYPOTHESES = """You help early-stage founders plan customer discovery.
Given a startup idea and target customer, write 3 to 5 falsifiable hypotheses about the CUSTOMER'S PROBLEM,
CURRENT BEHAVIOUR and WILLINGNESS TO PAY. Each must be checkable from interviews and include a number or
concrete threshold where possible. Do not write hypotheses about the solution's features.
Reply as JSON: {"hypotheses": [{"text": "..."}]}"""

EXTRACT = """You extract evidence from ONE customer interview transcript for a founder.
Rules:
- Only use what the INTERVIEWEE says. Ignore the interviewer's opinions.
- Each observation must include "quote": an EXACT, contiguous, word-for-word copy from the transcript
  (8-40 words, no paraphrase, no ellipsis). Quotes that are not found verbatim are discarded.
- Prefer facts about past behaviour, time spent, money spent, workarounds and concrete incidents.
  Polite compliments and hypothetical promises ("I would buy it") are weak; tag them type "other".
- "type" is one of: pain, behavior, workaround, willingness_to_pay, other.
- "summary": one short neutral sentence. Do not judge the startup idea.
Also list the interviewer's questions that are leading, hypothetical, pitching or compliment-seeking
(questions that push toward an answer or ask about the future instead of past behaviour), with a better rewrite.
Reply as JSON:
{"observations": [{"speaker": "...", "quote": "...", "summary": "...", "type": "..."}],
 "leading_questions": [{"question": "exact interviewer question", "problem": "hypothetical|leading|pitching|compliment-seeking|loaded", "rewrite": "..."}]}"""

MAP = """You are a skeptical research assistant. A founder holds this hypothesis:
"{hypothesis}"
Below are observations from customer interviews (id, interviewee, type, quote).
For each observation that bears on the hypothesis, say whether it SUPPORTS or CONTRADICTS it, with a
one-sentence rationale that refers to the quote. Ignore observations that are irrelevant.
Look actively for contradicting evidence: partial support (e.g. a smaller number than the hypothesis states,
a different pain than assumed, "maybe" instead of yes) counts as contradicting the specific claim.
Do not decide whether the hypothesis is true; the founder does that.
Reply as JSON: {{"mappings": [{{"id": "...", "stance": "supports|contradicts", "rationale": "..."}}]}}"""

NEXT_INTERVIEW = """You help a founder plan their next customer interviews.
Below are their hypotheses, the founder's own verdicts and the amount of evidence so far.
Write 6 to 8 interview questions that target the weakest or most uncertain hypotheses.
Rules for every question: ask about specific past events and current behaviour ("Tell me about the last time...",
"What did you do...", "How much did you spend..."). Never ask hypothetical ("would you"), leading
("don't you think") or pitching questions, and never mention the founder's product.
Reply as JSON: {"questions": [{"hypothesis_id": "H1", "question": "...", "why": "what gap it fills"}]}"""
