"""The agent's steps. Each step is a plain function so it can be tested with a fake LLM.

Flow: draft_hypotheses -> [CHECKPOINT 1: founder approves] -> analyze (extract + verify + map)
      -> [CHECKPOINT 2: founder reviews evidence and gives each verdict] -> next_interview_questions -> report
"""
from __future__ import annotations

import time
from typing import Any, Callable, Optional, Protocol

from . import prompts
from .models import (
    AnalysisResult,
    Hypothesis,
    LeadingQuestion,
    Mapping,
    Observation,
    Transcript,
    Verdict,
)
from .verify import is_interviewer_line, locate_quote, question_is_leading, rule_based_leading

MAX_CHARS_PER_CALL = 12_000  # keeps each call well inside free-tier context and rate limits
VALID_TYPES = {"pain", "behavior", "workaround", "willingness_to_pay", "other"}


class JsonLLM(Protocol):
    def json(self, system: str, user: str, step: str = "", max_tokens: int = 4096) -> dict[str, Any]: ...


Progress = Callable[[str, float], None]


def _noop(_msg: str, _frac: float) -> None:
    pass


# ------------------------------------------------------------------ step 1
def draft_hypotheses(llm: JsonLLM, idea: str, customer: str) -> list[Hypothesis]:
    data = llm.json(prompts.DRAFT_HYPOTHESES, f"Idea: {idea}\nTarget customer: {customer}", step="draft_hypotheses")
    texts = [str(h.get("text", "")).strip() for h in data.get("hypotheses", []) if isinstance(h, dict)]
    return [Hypothesis(id=f"H{i}", text=t) for i, t in enumerate([t for t in texts if t][:5], start=1)]


# ------------------------------------------------------------------ step 2
def chunk_lines(lines: list[str], max_chars: int = MAX_CHARS_PER_CALL) -> list[tuple[int, list[str]]]:
    """Split a long transcript into chunks of whole lines. Returns (first_line_no, lines)."""
    chunks, cur, size, start = [], [], 0, 1
    for n, line in enumerate(lines, start=1):
        if cur and size + len(line) > max_chars:
            chunks.append((start, cur))
            cur, size, start = [], 0, n
        cur.append(line)
        size += len(line) + 1
    if cur:
        chunks.append((start, cur))
    return chunks


def extract(llm: JsonLLM, t: Transcript) -> tuple[list[Observation], list[LeadingQuestion], int]:
    """Extract observations and leading questions from one transcript. Returns (obs, leading, rejected)."""
    lines = t.lines
    observations: list[Observation] = []
    leading: dict[int, LeadingQuestion] = {}
    rejected = 0
    seen_spans: set[tuple[int, int]] = set()

    for _start, chunk in chunk_lines(lines):
        data = llm.json(prompts.EXTRACT, "\n".join(chunk), step=f"extract:{t.id}")
        for raw in data.get("observations", []) or []:
            if not isinstance(raw, dict):
                continue
            found = locate_quote(str(raw.get("quote", "")), lines)
            if not found:
                rejected += 1
                continue
            ls, le, text, how = found
            if any(is_interviewer_line(lines[i - 1]) for i in range(ls, le + 1)):
                rejected += 1  # the interviewer's words are not customer evidence
                continue
            if (ls, le) in seen_spans:
                continue
            seen_spans.add((ls, le))
            typ = raw.get("type") if raw.get("type") in VALID_TYPES else "other"
            speaker = lines[ls - 1].split(":", 1)[0].strip() if ":" in lines[ls - 1] else str(raw.get("speaker", ""))
            observations.append(
                Observation(
                    id=f"{t.id}#{len(observations) + 1}",
                    transcript_id=t.id,
                    speaker=speaker,
                    quote=text,
                    summary=str(raw.get("summary", "")).strip(),
                    type=typ,
                    line_start=ls,
                    line_end=le,
                    match=how,
                )
            )
        for raw in data.get("leading_questions", []) or []:
            if not isinstance(raw, dict):
                continue
            found = locate_quote(str(raw.get("question", "")), lines)
            # only keep flags that point at a real interviewer line
            if not found or not is_interviewer_line(lines[found[0] - 1]):
                continue
            n = found[0]
            leading[n] = LeadingQuestion(
                transcript_id=t.id, line=n, question=found[2], problem=str(raw.get("problem", "leading")),
                rewrite=str(raw.get("rewrite", "")), source="llm",
            )

    # deterministic rules catch what the model missed, at zero token cost
    for n, q, problem, advice in rule_based_leading(lines):
        if n not in leading:
            leading[n] = LeadingQuestion(transcript_id=t.id, line=n, question=q, problem=problem, rewrite=advice, source="rule")
    return observations, sorted(leading.values(), key=lambda x: x.line), rejected


# ------------------------------------------------------------------ step 3
def map_evidence(llm: JsonLLM, h: Hypothesis, observations: list[Observation], names: dict[str, str]) -> list[Mapping]:
    if not observations:
        return []
    by_id = {o.id: o for o in observations}
    listing = "\n".join(
        f'{o.id} | {names.get(o.transcript_id, o.speaker)} | {o.type} | "{o.quote}"' for o in observations
    )
    data = llm.json(prompts.MAP.format(hypothesis=h.text), listing, step=f"map:{h.id}")
    out: list[Mapping] = []
    seen: set[str] = set()
    for raw in data.get("mappings", []) or []:
        if not isinstance(raw, dict):
            continue
        oid, stance = str(raw.get("id", "")).strip(), str(raw.get("stance", "")).lower().strip()
        if oid not in by_id or oid in seen or stance not in ("supports", "contradicts"):
            continue  # unknown ids and bad labels are dropped, never guessed
        seen.add(oid)
        out.append(Mapping(hypothesis_id=h.id, observation_id=oid, stance=stance, rationale=str(raw.get("rationale", "")).strip()))
    return out


def analyze(
    llm: JsonLLM,
    hypotheses: list[Hypothesis],
    transcripts: list[Transcript],
    progress: Progress = _noop,
) -> AnalysisResult:
    started = time.time()
    res = AnalysisResult()
    total = len(transcripts) + len(hypotheses)
    done = 0
    for t in transcripts:
        progress(f"Reading {t.name}", done / total)
        try:
            obs, lead, rej = extract(llm, t)
            res.observations += obs
            res.leading_questions += lead
            res.rejected_quotes += rej
        except Exception as exc:  # one bad file must not kill the run
            res.errors.append(f"{t.name}: {exc}")
        done += 1
    names = {t.id: t.name for t in transcripts}
    for h in hypotheses:
        progress(f"Weighing evidence for {h.id}", done / total)
        try:
            res.mappings += map_evidence(llm, h, res.observations, names)
        except Exception as exc:
            res.errors.append(f"Mapping {h.id}: {exc}")
        done += 1
    progress("Done", 1.0)
    res.seconds = time.time() - started
    return res


# ------------------------------------------------------------------ step 4
def next_interview_questions(
    llm: JsonLLM, hypotheses: list[Hypothesis], verdicts: dict[str, Verdict], counts: dict[str, tuple[int, int, int]]
) -> list[dict[str, str]]:
    """counts[hid] = (supports, contradicts, distinct interviewees)."""
    lines = []
    for h in hypotheses:
        v = verdicts.get(h.id)
        s, c, n = counts.get(h.id, (0, 0, 0))
        lines.append(f"{h.id}: {h.text}\n  founder verdict: {v.label if v else 'none'}; "
                     f"supporting {s}, contradicting {c}, from {n} interviewees")
    data = llm.json(prompts.NEXT_INTERVIEW, "\n".join(lines), step="next_interview")
    out = []
    for q in data.get("questions", []) or []:
        if not isinstance(q, dict) or not q.get("question"):
            continue
        problem = question_is_leading(str(q["question"]))
        out.append({
            "hypothesis_id": str(q.get("hypothesis_id", "")),
            "question": str(q["question"]).strip(),
            "why": str(q.get("why", "")).strip(),
            # the agent checks its own output with the same rules it applies to the founder
            "warning": f"Possibly {problem}; consider rewording." if problem else "",
        })
    return out


# ------------------------------------------------------------------ helpers
def effective_mappings(res: AnalysisResult, overrides: dict[str, str]) -> list[Mapping]:
    """Apply founder overrides. overrides['H1|obs_id'] = 'supports' | 'contradicts' | 'irrelevant'."""
    out = []
    for m in res.mappings:
        choice = overrides.get(f"{m.hypothesis_id}|{m.observation_id}", m.stance)
        if choice == "irrelevant":
            continue
        out.append(m if choice == m.stance else m.model_copy(update={"stance": choice}))
    return out


def evidence_counts(res: AnalysisResult, mappings: list[Mapping], hid: str) -> tuple[int, int, int]:
    ms = [m for m in mappings if m.hypothesis_id == hid]
    people = {res.observation(m.observation_id).transcript_id for m in ms if res.observation(m.observation_id)}
    return (sum(m.stance == "supports" for m in ms), sum(m.stance == "contradicts" for m in ms), len(people))


def override_count(res: AnalysisResult, overrides: dict[str, str]) -> int:
    return sum(1 for m in res.mappings if overrides.get(f"{m.hypothesis_id}|{m.observation_id}", m.stance) != m.stance)


def load_transcript(name: str, raw: bytes | str, tid: Optional[str] = None) -> Transcript:
    text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
    if name.lower().endswith(".vtt"):
        text = _strip_vtt(text)
    stem = tid or name.rsplit(".", 1)[0]
    return Transcript(id=stem, name=stem.replace("_", " "), text=text.replace("\r\n", "\n"))


def _strip_vtt(text: str) -> str:
    keep = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s == "WEBVTT" or "-->" in s or s.isdigit() or s.startswith("NOTE"):
            continue
        # "<v Marco>text" -> "Marco: text"
        if s.startswith("<v ") and ">" in s:
            who, rest = s[3:].split(">", 1)
            s = f"{who.strip()}: {rest.replace('</v>', '').strip()}"
        keep.append(s)
    return "\n".join(keep)
