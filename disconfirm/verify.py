"""Deterministic checks that do not trust the model.

- Every quote must appear in the source transcript, or it is dropped.
- Line numbers are computed here from where the quote is found, never copied from the model.
- A rule-based detector flags leading interview questions without any LLM call.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

from rapidfuzz import fuzz

FUZZY_THRESHOLD = 90


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def _strip_speaker(line: str) -> str:
    return re.sub(r"^\s*[^:]{1,40}:\s*", "", line)


NEGATION_RE = re.compile(r"\b(?:not|no|never|nothing|nobody|none|neither|nor|without)\b|n't\b")


def _negations(s: str) -> int:
    """Parity of negations. A near-copy that flips one ("would" vs "wouldn't") means the opposite, so it isn't a match."""
    return len(NEGATION_RE.findall(s)) % 2


def _aligned(q: str, body: str) -> str:
    """The part of `body` that the fuzzy match lined up with `q` (all of it when the quote is the longer one)."""
    if len(q) > len(body):
        return body
    al = fuzz.partial_ratio_alignment(q, body)
    # widen to whole words so a negation like "n't" at the edge is not cut off
    start = body.rfind(" ", 0, al.dest_start) + 1
    end = body.find(" ", al.dest_end)
    return body[start: end if end != -1 else len(body)]


def locate_quote(quote: str, lines: list[str]) -> Optional[tuple[int, int, str, str]]:
    """Find `quote` in `lines`.

    Returns (line_start, line_end, matched_text, "exact" | "fuzzy") with 1-based lines, or None.
    The quote may span several consecutive lines. The returned text is the source text, so
    whatever the founder sees is what the interviewee actually said.
    """
    q = _norm(quote.strip(" \"'"))
    if len(q) < 8:
        return None
    # Speaker prefix is stripped so a quote without "Marco:" still matches.
    bodies = [_norm(_strip_speaker(l)) for l in lines]

    # 1) exact match inside one line or a window of up to 3 consecutive lines
    for span in (1, 2, 3):
        for i in range(len(bodies) - span + 1):
            window = " ".join(b for b in bodies[i : i + span] if b)
            if q in window:
                return i + 1, i + span, _original(lines, i, span, q), "exact"

    # 2) fuzzy match (small models drop a word or fix a typo); only on single lines
    best: tuple[float, int] = (0.0, -1)
    for i, b in enumerate(bodies):
        if not b:
            continue
        score = fuzz.partial_ratio(q, b) if len(q) <= len(b) else fuzz.ratio(q, b)
        if score > best[0]:
            best = (score, i)
    if best[0] >= FUZZY_THRESHOLD and best[1] >= 0 and _negations(q) == _negations(_aligned(q, bodies[best[1]])):
        i = best[1]
        return i + 1, i + 1, _strip_speaker(lines[i]).strip(), "fuzzy"
    return None


def _original(lines: list[str], i: int, span: int, q_norm: str) -> str:
    """Return the quote with the original casing and punctuation from the source."""
    joined = " ".join(_strip_speaker(l).strip() for l in lines[i : i + span])
    norm_joined = _norm(joined)
    pos = norm_joined.find(q_norm)
    if pos >= 0 and len(norm_joined) == len(re.sub(r"\s+", " ", joined).strip()):
        flat = re.sub(r"\s+", " ", joined).strip()
        return flat[pos : pos + len(q_norm)]
    return joined


# --------------------------------------------------------------- interviewer bias
INTERVIEWER_RE = re.compile(r"^\s*(interviewer|founder|me|q|int)\s*:", re.I)

LEADING_RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("pricing-hypothetical", re.compile(r"\bhow much would you pay\b|\bwould you pay\b", re.I),
     "Ask what they currently spend on this problem."),
    ("leading", re.compile(r"\b(wouldn't|don't you|isn't it|aren't you|doesn't it|right\?)", re.I),
     "Remove the suggested answer; ask an open question."),
    ("hypothetical",
     re.compile(r"\bwould you\b|\bwould it (help|make|be (useful|great|helpful|nice|easier|better))\b|\bif there (was|were)\b|\bimagine\b|\bwill you\b", re.I),
     "Ask about what they did last time, not what they would do."),
    ("compliment-seeking", re.compile(r"\b(do you like|what do you think of|do you think) (my|our|the) (idea|app|product)\b", re.I),
     "Compliments are not evidence; ask about their last occurrence of the problem."),
    ("loaded", re.compile(r"\bhow (much|annoying|painful|frustrating)\b.*\b(hate|annoy|pain|frustrat)", re.I),
     "Don't assume the pain; ask how they handle it today."),
]


def is_interviewer_line(line: str) -> bool:
    return bool(INTERVIEWER_RE.match(line))


def rule_based_leading(lines: list[str]) -> list[tuple[int, str, str, str]]:
    """Return (line_no, question, problem, advice) for interviewer lines matching a rule."""
    out = []
    for n, line in enumerate(lines, start=1):
        if not is_interviewer_line(line):
            continue
        for problem, rx, advice in LEADING_RULES:
            if rx.search(line):
                out.append((n, _strip_speaker(line).strip(), problem, advice))
                break
    return out


def question_is_leading(question: str) -> Optional[str]:
    """Used to self-check the agent's own suggested interview questions."""
    for problem, rx, _ in LEADING_RULES:
        if rx.search(question):
            return problem
    return None
