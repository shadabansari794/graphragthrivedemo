"""Unit tests for the pure bi-temporal application logic (no databases involved)."""
from __future__ import annotations

from datetime import date, datetime

import pytest

from graph.ontology import AppetiteLevel, CommitmentStage, Fact, NodeLabel, RelationType
from graph.temporal import Action, OpenFact, decide


def _fact(relation: RelationType, subject="firm-lp", obj="fund-x", *,
          stage: CommitmentStage | None = None, appetite: AppetiteLevel | None = None,
          confidence: float = 0.95) -> Fact:
    return Fact(
        relation=relation,
        subject_id=subject,
        subject_label=NodeLabel.FIRM if subject.startswith("firm") else NodeLabel.PERSON,
        object_id=obj,
        object_label=NodeLabel.FUND if obj.startswith("fund") else NodeLabel.FIRM,
        stage=stage, appetite=appetite,
        valid_from=date(2025, 6, 1), valid_to=None,
        extracted_from_meeting_id="m099",
        extracted_at=datetime(2025, 6, 1),
        confidence=confidence, source_quote="q",
    )


def test_insert_when_slot_empty():
    fact = _fact(RelationType.COMMITTED_TO, stage=CommitmentStage.CONSIDERING)
    assert decide(fact, None) == (Action.INSERT, None)


def test_low_confidence_goes_to_review_even_with_empty_slot():
    fact = _fact(RelationType.COMMITTED_TO, stage=CommitmentStage.CONSIDERING, confidence=0.5)
    action, detail = decide(fact, None)
    assert action is Action.REVIEW_LOW_CONFIDENCE
    assert "0.50" in detail


def test_same_stage_restated_is_duplicate():
    fact = _fact(RelationType.COMMITTED_TO, stage=CommitmentStage.SOFT_CIRCLED)
    open_fact = OpenFact(object_id="fund-x", stage="soft-circled")
    assert decide(fact, open_fact) == (Action.SKIP_DUPLICATE, None)


def test_stage_progression_supersedes():
    fact = _fact(RelationType.COMMITTED_TO, stage=CommitmentStage.COMMITTED)
    open_fact = OpenFact(object_id="fund-x", stage="soft-circled")
    assert decide(fact, open_fact) == (Action.SUPERSEDE, None)


def test_stage_regression_is_contradiction():
    fact = _fact(RelationType.COMMITTED_TO, stage=CommitmentStage.CONSIDERING)
    open_fact = OpenFact(object_id="fund-x", stage="committed")
    action, detail = decide(fact, open_fact)
    assert action is Action.REVIEW_CONTRADICTION
    assert "regression" in detail


def test_appetite_change_supersedes():
    fact = _fact(RelationType.HAS_APPETITE_FOR, obj="firm-gp", appetite=AppetiteLevel.LOW)
    open_fact = OpenFact(object_id="firm-gp", appetite="high")
    assert decide(fact, open_fact) == (Action.SUPERSEDE, None)


def test_works_at_new_employer_supersedes():
    fact = _fact(RelationType.WORKS_AT, subject="p-jane", obj="firm-new")
    open_fact = OpenFact(object_id="firm-old")  # single-valued slot: object differs => new employer
    assert decide(fact, open_fact) == (Action.SUPERSEDE, None)
