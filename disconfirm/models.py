"""Shared data types. Every module in the pipeline speaks these."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

ObservationType = Literal["pain", "behavior", "workaround", "willingness_to_pay", "other"]
Stance = Literal["supports", "contradicts"]
VerdictLabel = Literal["validated", "invalidated", "need_more_data"]


class Hypothesis(BaseModel):
    id: str  # "H1", "H2", ...
    text: str


class Transcript(BaseModel):
    id: str  # file stem, e.g. "interview_01_marco"
    name: str  # display name
    text: str

    @property
    def lines(self) -> list[str]:
        return self.text.splitlines()


class Observation(BaseModel):
    """One atomic fact from an interview, backed by a quote that code has verified."""

    id: str  # "<transcript_id>#<n>"
    transcript_id: str
    speaker: str
    quote: str  # the exact text as it appears in the transcript
    summary: str
    type: ObservationType = "other"
    line_start: int  # 1-based, computed by verify.py, never taken from the LLM
    line_end: int
    match: Literal["exact", "fuzzy"] = "exact"


class LeadingQuestion(BaseModel):
    transcript_id: str
    line: int
    question: str
    problem: str  # e.g. "hypothetical", "leading", "pitching", "compliment-seeking"
    rewrite: str = ""
    source: Literal["llm", "rule"] = "llm"


class Mapping(BaseModel):
    """The agent's proposal that an observation bears on a hypothesis. The founder can override it."""

    hypothesis_id: str
    observation_id: str
    stance: Stance
    rationale: str
    source: Literal["agent", "founder"] = "agent"  # "founder": evidence the agent missed, added at checkpoint 2


class Verdict(BaseModel):
    """Only a human sets this. The agent never writes a Verdict."""

    hypothesis_id: str
    label: VerdictLabel
    rationale: str
    change_my_mind: str = ""


class AnalysisResult(BaseModel):
    observations: list[Observation] = Field(default_factory=list)
    leading_questions: list[LeadingQuestion] = Field(default_factory=list)
    mappings: list[Mapping] = Field(default_factory=list)
    rejected_quotes: int = 0  # quotes the LLM produced that are not in the source text
    errors: list[str] = Field(default_factory=list)  # per-file failures that did not stop the run
    seconds: float = 0.0

    def observation(self, obs_id: str) -> Optional[Observation]:
        return next((o for o in self.observations if o.id == obs_id), None)
