"""Pure bi-temporal application logic — no database imports, fully unit-testable.

Given the currently-open fact in a slot and an incoming fact, decide what the loader should do.
New meetings never delete facts: they close validity intervals and open new ones. Suspicious
transitions (commitment stage regressions) are routed to human review instead of auto-applied.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from graph.ontology import Fact, RelationType

# Below this, a fact is not auto-applied; it goes to the review queue.
CONFIDENCE_FLOOR = 0.75


class Action(str, Enum):
    INSERT = "insert"              # no open fact in slot → create open edge
    SUPERSEDE = "supersede"        # close the open edge at new.valid_from, insert new
    SKIP_DUPLICATE = "skip"        # same value re-stated → keep existing edge
    REVIEW_LOW_CONFIDENCE = "review_low_confidence"
    REVIEW_CONTRADICTION = "review_contradiction"


@dataclass
class OpenFact:
    """Minimal view of the currently-open edge in a slot, as read from the graph."""

    object_id: str
    stage: str | None = None
    appetite: str | None = None


def _value(relation: RelationType, object_id: str, stage: str | None, appetite: str | None) -> tuple:
    """The comparable 'current value' of a slot for duplicate/supersede decisions."""
    if relation is RelationType.COMMITTED_TO:
        return (object_id, stage)
    if relation is RelationType.HAS_APPETITE_FOR:
        return (object_id, appetite)
    return (object_id,)


_STAGE_RANK = {"considering": 0, "soft-circled": 1, "committed": 2, "closed": 3}


def decide(new: Fact, open_fact: OpenFact | None) -> tuple[Action, str | None]:
    """Return (action, detail). ``detail`` explains contradictions for the review queue."""
    if new.confidence < CONFIDENCE_FLOOR:
        return Action.REVIEW_LOW_CONFIDENCE, (
            f"confidence {new.confidence:.2f} below floor {CONFIDENCE_FLOOR}"
        )
    if open_fact is None:
        return Action.INSERT, None

    new_val = _value(new.relation, new.object_id, new.stage and new.stage.value,
                     new.appetite and new.appetite.value)
    old_val = _value(new.relation, open_fact.object_id, open_fact.stage, open_fact.appetite)
    if new_val == old_val:
        return Action.SKIP_DUPLICATE, None

    # Commitment stages only move forward; a regression is a contradiction for a human to resolve.
    if new.relation is RelationType.COMMITTED_TO and new.object_id == open_fact.object_id:
        new_rank = _STAGE_RANK.get(new.stage.value if new.stage else "", -1)
        old_rank = _STAGE_RANK.get(open_fact.stage or "", -1)
        if new_rank < old_rank:
            return Action.REVIEW_CONTRADICTION, (
                f"stage regression: {open_fact.stage!r} -> {new.stage.value if new.stage else None!r}"
            )

    return Action.SUPERSEDE, None
