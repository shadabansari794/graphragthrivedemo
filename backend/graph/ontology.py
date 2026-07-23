"""The shared ontology contract for TemporalMind.

Pure pydantic v2 — no Neo4j imports — so every layer (datagen ground truth, extraction output, the
graph store, retrieval, allocation) speaks the same typed vocabulary. Phase 2's GraphStore persists
these models; Phase 1's datagen emits them as ground truth.

Design: nodes are lightweight identity records; the interesting temporal information lives on ``Fact``
edges, each of which is **bi-temporal** — it carries world-time validity (``valid_from`` / ``valid_to``)
*and* provenance (``extracted_from_meeting_id`` + ``extracted_at``), plus a confidence and a source quote.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


# --------------------------------------------------------------------------- enums


class FirmKind(str, Enum):
    LP = "LP"
    GP = "GP"


class NodeLabel(str, Enum):
    PERSON = "Person"
    FIRM = "Firm"
    FUND = "Fund"
    STRATEGY = "Strategy"
    GEOGRAPHY = "Geography"
    MEETING = "Meeting"


class RelationType(str, Enum):
    WORKS_AT = "WORKS_AT"            # Person -> Firm
    ATTENDED = "ATTENDED"           # Person -> Meeting
    HAS_APPETITE_FOR = "HAS_APPETITE_FOR"  # Firm(LP) -> Strategy | Geography  (+appetite)
    COMMITTED_TO = "COMMITTED_TO"   # Firm(LP) -> Fund  (+stage)
    MANAGES = "MANAGES"             # Firm(GP) -> Fund
    FOCUSES_ON = "FOCUSES_ON"       # Fund -> Strategy | Geography
    INTRODUCED_BY = "INTRODUCED_BY"  # Firm -> Firm  (via a person, captured in source_quote)


class CommitmentStage(str, Enum):
    """The lifecycle a prospective LP commitment walks through."""

    CONSIDERING = "considering"
    SOFT_CIRCLED = "soft-circled"
    COMMITTED = "committed"
    CLOSED = "closed"

    @property
    def rank(self) -> int:
        return _STAGE_ORDER.index(self)


_STAGE_ORDER = [
    CommitmentStage.CONSIDERING,
    CommitmentStage.SOFT_CIRCLED,
    CommitmentStage.COMMITTED,
    CommitmentStage.CLOSED,
]


class AppetiteLevel(str, Enum):
    NONE = "none"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


# --------------------------------------------------------------------------- nodes


class Person(BaseModel):
    id: str
    name: str
    role: str | None = None
    aliases: list[str] = Field(default_factory=list)
    label: Literal[NodeLabel.PERSON] = NodeLabel.PERSON


class Firm(BaseModel):
    id: str
    name: str
    kind: FirmKind
    geography: str | None = None
    aliases: list[str] = Field(default_factory=list)
    label: Literal[NodeLabel.FIRM] = NodeLabel.FIRM


class Fund(BaseModel):
    id: str
    name: str
    gp_firm_id: str
    strategy_id: str
    geography_id: str
    vintage: int | None = None
    target_size_musd: float | None = None
    aliases: list[str] = Field(default_factory=list)
    label: Literal[NodeLabel.FUND] = NodeLabel.FUND


class Strategy(BaseModel):
    id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    label: Literal[NodeLabel.STRATEGY] = NodeLabel.STRATEGY


class Geography(BaseModel):
    id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    label: Literal[NodeLabel.GEOGRAPHY] = NodeLabel.GEOGRAPHY


class Meeting(BaseModel):
    id: str
    date: date
    title: str
    participants: list[str] = Field(default_factory=list)  # person ids
    firm_ids: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- fact edge


class Fact(BaseModel):
    """A single bi-temporal, provenanced relationship assertion — the atom of the graph."""

    relation: RelationType
    subject_id: str
    subject_label: NodeLabel
    object_id: str
    object_label: NodeLabel

    # relation-specific attributes
    stage: CommitmentStage | None = None       # COMMITTED_TO only
    appetite: AppetiteLevel | None = None       # HAS_APPETITE_FOR only

    # world-time validity
    valid_from: date
    valid_to: date | None = None                # None => still valid

    # provenance
    extracted_from_meeting_id: str
    extracted_at: datetime
    confidence: float = Field(ge=0.0, le=1.0)
    source_quote: str

    @model_validator(mode="after")
    def _check_attrs(self) -> "Fact":
        if self.relation is RelationType.COMMITTED_TO and self.stage is None:
            raise ValueError("COMMITTED_TO facts must carry a stage")
        if self.relation is RelationType.HAS_APPETITE_FOR and self.appetite is None:
            raise ValueError("HAS_APPETITE_FOR facts must carry an appetite level")
        return self

    @property
    def is_valid_now(self) -> bool:
        return self.valid_to is None

    def key(self) -> tuple:
        """Identity of the *slot* this fact occupies — used for temporal invalidation.

        Two facts with the same key describe the same real-world relationship slot and therefore
        supersede one another over time (e.g. a person's current employer). The object is included
        for many-valued relations (a fund can FOCUS_ON several strategies simultaneously) but
        excluded conceptually for single-valued ones via :func:`slot_key`.
        """
        return (self.relation, self.subject_id, self.object_id)

    def slot_key(self) -> tuple:
        """The invalidation slot. For single-valued relations the object is *not* part of the slot
        (a new employer replaces the old); for multi-valued ones it is."""
        if self.relation in _SINGLE_VALUED:
            return (self.relation, self.subject_id)
        return (self.relation, self.subject_id, self.object_id)


# Relations where a subject has exactly one currently-valid object → a new one invalidates the old.
_SINGLE_VALUED = {RelationType.WORKS_AT}
# COMMITTED_TO is single-valued *per (LP, fund)* on stage: same subject+object, new stage supersedes.
