"""Typed payloads for LLM fact extraction.

``RawExtraction`` is what the LLM returns (via forced tool-use); it is validated and resolved
against the universe roster before becoming an ontology :class:`graph.ontology.Fact`.
"""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from graph.ontology import AppetiteLevel, CommitmentStage, RelationType

# Relations the extractor is asked to find (the demo's queryable vocabulary).
EXTRACTABLE_RELATIONS = [
    RelationType.WORKS_AT,
    RelationType.MANAGES,
    RelationType.FOCUSES_ON,
    RelationType.HAS_APPETITE_FOR,
    RelationType.COMMITTED_TO,
]


class RawFact(BaseModel):
    """One fact as the LLM emits it — canonical ids, not free text."""

    relation: RelationType
    subject_id: str
    object_id: str
    stage: CommitmentStage | None = None
    appetite: AppetiteLevel | None = None
    valid_from: date | None = None  # None => meeting date
    confidence: float = Field(ge=0.0, le=1.0)
    quote: str


class RawExtraction(BaseModel):
    facts: list[RawFact] = Field(default_factory=list)


# JSON schema handed to Groq tool-calling. Kept flat and enum-constrained so open-source models
# reliably conform.
EXTRACTION_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "relation": {
                        "type": "string",
                        "enum": [r.value for r in EXTRACTABLE_RELATIONS],
                    },
                    "subject_id": {"type": "string"},
                    "object_id": {"type": "string"},
                    "stage": {
                        "type": ["string", "null"],
                        "enum": [s.value for s in CommitmentStage] + [None],
                    },
                    "appetite": {
                        "type": ["string", "null"],
                        "enum": [a.value for a in AppetiteLevel] + [None],
                    },
                    "valid_from": {"type": ["string", "null"]},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "quote": {"type": "string"},
                },
                "required": ["relation", "subject_id", "object_id", "confidence", "quote"],
            },
        }
    },
    "required": ["facts"],
}
