"""Data models for the synthetic universe and the scripted meeting scenario.

The scenario is *authored* as typed facts (``FactIntent``) attached to planned meetings. Ground truth
is derived directly from these intents — never re-parsed from the generated prose — so evaluation has
an exact, typed answer key. The LLM's only job is to render believable transcript prose around facts
we already know.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field

from graph.ontology import (
    AppetiteLevel,
    CommitmentStage,
    Fact,
    Firm,
    Fund,
    Geography,
    NodeLabel,
    Person,
    RelationType,
    Strategy,
)


class Universe(BaseModel):
    """The fictional world: firms, funds, people, and the strategy/geography taxonomy."""

    strategies: list[Strategy]
    geographies: list[Geography]
    firms: list[Firm]
    funds: list[Fund]
    people: list[Person]

    def by_id(self) -> dict[str, Any]:
        idx: dict[str, Any] = {}
        for group in (self.strategies, self.geographies, self.firms, self.funds, self.people):
            for item in group:
                idx[item.id] = item
        return idx


class FactIntent(BaseModel):
    """An authored relationship assertion, minus the meeting-derived provenance fields.

    ``claim`` is a natural-language rendering used both as the ground-truth ``source_quote`` and as a
    hint to the transcript generator, so the prose and the answer key stay aligned.
    """

    relation: RelationType
    subject_id: str
    subject_label: NodeLabel
    object_id: str
    object_label: NodeLabel
    stage: CommitmentStage | None = None
    appetite: AppetiteLevel | None = None
    claim: str
    confidence: float = 1.0

    def to_fact(self, meeting_id: str, meeting_date: date) -> Fact:
        return Fact(
            relation=self.relation,
            subject_id=self.subject_id,
            subject_label=self.subject_label,
            object_id=self.object_id,
            object_label=self.object_label,
            stage=self.stage,
            appetite=self.appetite,
            valid_from=meeting_date,
            valid_to=None,
            extracted_from_meeting_id=meeting_id,
            extracted_at=datetime(meeting_date.year, meeting_date.month, meeting_date.day),
            confidence=self.confidence,
            source_quote=self.claim,
        )


class MeetingPlan(BaseModel):
    """A single planned meeting: who, when, and which facts it asserts."""

    id: str
    date: date
    title: str
    lp_firm_id: str | None = None
    gp_firm_id: str | None = None
    participant_ids: list[str] = Field(default_factory=list)
    facts: list[FactIntent] = Field(default_factory=list)
    # Free-form narrative beats to give the LLM texture (not part of ground truth).
    talking_points: list[str] = Field(default_factory=list)
    # Tags describing what temporal phenomenon this meeting exercises (for eval-set construction).
    scenario_tags: list[str] = Field(default_factory=list)

    def ground_truth_facts(self) -> list[Fact]:
        return [fi.to_fact(self.id, self.date) for fi in self.facts]


class GroundTruth(BaseModel):
    """Serialised answer key emitted alongside each transcript."""

    meeting_id: str
    date: date
    title: str
    participant_ids: list[str]
    scenario_tags: list[str]
    facts: list[Fact]
