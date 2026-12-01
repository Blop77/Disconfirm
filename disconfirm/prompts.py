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
- Extract evidence AGAINST a problem just as carefully as evidence for it: statements that the current way
  works fine, that the problem is rare or small, that someone else handles it, that they already pay for or
  abandoned a solution, that a different problem matters more, or reasons they would not adopt something new.
  Founders tend to miss these; they are the most valuable observations.
- Cover the whole interview: usually 4-10 observations, one per distinct fact.
- "type" is one of: pain, behavior, workaround, willingness_to_pay, other.
- "summary": one short neutral sentence. Do not judge the startup idea.
Also list the interviewer's questions that are leading, hypothetical, pitching or compliment-seeking
(questions that push toward an answer, assume the pain, ask about the future, or ask for an opinion on the
idea), with a better rewrite. Neutral questions about past or current behaviour, current tools, spending
or feelings ("How do you handle...?", "Do you pay for...?", "How do you feel about...?") are GOOD questions:
do not flag them.
Reply as JSON:
{"observations": [{"speaker": "...", "quote": "...", "summary": "...", "type": "..."}],
 "leading_questions": [{"question": "exact interviewer question", "problem": "hypothetical|leading|pitching|compliment-seeking|loaded", "rewrite": "..."}]}"""

MAP = """You are a skeptical research assistant. A founder holds this hypothesis:
"{hypothesis}"
Below are observations from customer interviews (id, interviewee, type, quote).
Go through EVERY observation and label it "supports", "contradicts" or "irrelevant" for this hypothesis,
with a one-sentence rationale that refers to the quote.
Think about indirect implications, not only direct mentions. An observation CONTRADICTS the hypothesis if it
implies the claim is false or weaker than stated, for example:
- a smaller number than the hypothesis states, or the situation is rare or handled by someone else;
- the current way works acceptably, or a different problem matters more;
- for willingness to pay: hesitation or "maybe", thin margins, already paying for a tool that covers this,
  having abandoned a similar tool, or someone else controlling the budget or adoption.
Stay on the hypothesis's own topic. An observation about a DIFFERENT topic is "irrelevant", even if it is
negative for the startup in general (e.g. a comment about price is irrelevant to a hypothesis about time
spent; a comment about time is irrelevant to a hypothesis about willingness to pay). Most observations are
irrelevant to any single hypothesis. Never stretch a link to find evidence.
Do not decide whether the hypothesis is true overall; the founder does that.
Reply as JSON: {{"mappings": [{{"id": "...", "stance": "supports|contradicts|irrelevant", "rationale": "..."}}]}}"""

NEXT_INTERVIEW = """You help a founder plan their next customer interviews.
Below are their hypotheses, the founder's own verdicts and the amount of evidence so far.
Write 6 to 8 interview questions that target the weakest or most uncertain hypotheses.
Rules for every question: ask about specific past events and current behaviour ("Tell me about the last time...",
"What did you do...", "How much did you spend..."). Never ask hypothetical ("would you"), leading
("don't you think") or pitching questions, and never mention the founder's product.
Reply as JSON: {"questions": [{"hypothesis_id": "H1", "question": "...", "why": "what gap it fills"}]}"""
