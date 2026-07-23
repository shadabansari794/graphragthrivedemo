"""Phase 1 tests — the synthetic universe and scripted scenario are the eval ground truth, so these
assert the *shape and completeness* of the injected temporal evolution, not just that code runs."""
from __future__ import annotations

import json
from collections import defaultdict

import pytest

from graph.ontology import AppetiteLevel, CommitmentStage, Fact, FirmKind, RelationType
from datagen.generate import build_dataset
from datagen.scenario import build_scenario
from datagen.universe import build_universe


# --------------------------------------------------------------------------- universe


def test_universe_cardinality_and_refs():
    universe, seed_employment = build_universe()
    lps = [f for f in universe.firms if f.kind is FirmKind.LP]
    gps = [f for f in universe.firms if f.kind is FirmKind.GP]
    assert len(lps) == 12
    assert len(gps) == 8
    assert len(universe.funds) == 10
    assert len(universe.people) == 30
    assert len(universe.strategies) >= 8
    assert len(universe.geographies) >= 7

    idx = universe.by_id()
    # every fund references a real GP firm, strategy, geography
    for fund in universe.funds:
        assert idx[fund.gp_firm_id].kind is FirmKind.GP
        assert fund.strategy_id in idx and fund.geography_id in idx
    # every person has a seed employer that exists
    for pid, firm_id in seed_employment.items():
        assert firm_id in idx
        assert pid in idx


# --------------------------------------------------------------------------- scenario


@pytest.fixture(scope="module")
def plans():
    return build_scenario()


def test_meetings_count_and_chronology(plans):
    assert 45 <= len(plans) <= 55, f"expected ~50 meetings, got {len(plans)}"
    dates = [p.date for p in plans]
    assert dates == sorted(dates), "meetings must be chronological"
    ids = [p.id for p in plans]
    assert ids == sorted(ids), "ids must be assigned in chronological order"
    assert len(set(ids)) == len(ids), "ids must be unique"


def test_all_ground_truth_facts_are_valid(plans):
    # Fact model validation enforces stage on COMMITTED_TO, appetite on HAS_APPETITE_FOR, etc.
    total = 0
    for plan in plans:
        for fact in plan.ground_truth_facts():
            assert isinstance(fact, Fact)
            assert fact.valid_from == plan.date
            assert fact.extracted_from_meeting_id == plan.id
            total += 1
    assert total > 100


def test_at_least_four_lps_change_appetite(plans):
    # group HAS_APPETITE_FOR facts by (lp, target); a change = >1 distinct appetite level over time
    by_slot: dict[tuple, list[tuple]] = defaultdict(list)
    for plan in plans:
        for fi in plan.facts:
            if fi.relation is RelationType.HAS_APPETITE_FOR:
                by_slot[(fi.subject_id, fi.object_id)].append((plan.date, fi.appetite))
    changed_lps = {
        slot[0]
        for slot, seq in by_slot.items()
        if len({lvl for _d, lvl in seq}) > 1
    }
    assert len(changed_lps) >= 4, f"need >=4 LPs with changing appetite, got {changed_lps}"


def test_three_people_switch_firms(plans):
    by_person: dict[str, list[tuple]] = defaultdict(list)
    for plan in plans:
        for fi in plan.facts:
            if fi.relation is RelationType.WORKS_AT:
                by_person[fi.subject_id].append((plan.date, fi.object_id))
    switchers = {
        pid for pid, seq in by_person.items()
        if len({firm for _d, firm in seq}) > 1
    }
    assert len(switchers) >= 3, f"need >=3 job switchers, got {switchers}"


def test_six_commitments_progress_through_stages(plans):
    by_slot: dict[tuple, list[tuple]] = defaultdict(list)
    for plan in plans:
        for fi in plan.facts:
            if fi.relation is RelationType.COMMITTED_TO:
                by_slot[(fi.subject_id, fi.object_id)].append((plan.date, fi.stage))
    full_progressions = 0
    for _slot, seq in by_slot.items():
        stages = [stage for _d, stage in sorted(seq)]
        if (CommitmentStage.CONSIDERING in stages and CommitmentStage.SOFT_CIRCLED in stages
                and CommitmentStage.COMMITTED in stages and CommitmentStage.CLOSED in stages):
            full_progressions += 1
    assert full_progressions == 6, f"need exactly 6 full commitment progressions, got {full_progressions}"


def test_three_contradictions_present(plans):
    contradiction_meetings = [p for p in plans if "contradiction" in p.scenario_tags]
    tags = {t for p in contradiction_meetings for t in p.scenario_tags if t.startswith("contradiction-") and t not in {"contradiction-a", "contradiction-b"}}
    assert len(tags) == 3, f"need 3 distinct contradiction pairs, got {tags}"
    # each pair has an 'a' and a 'b' side
    for pair_tag in tags:
        sides = [p for p in contradiction_meetings if pair_tag in p.scenario_tags]
        assert len(sides) == 2, f"pair {pair_tag} should have 2 meetings"


# --------------------------------------------------------------------------- generation (offline)


def test_build_dataset_offline(tmp_path):
    out = tmp_path / "transcripts"
    universe_path = tmp_path / "universe.json"
    ids = build_dataset(out_dir=out, universe_path=universe_path, use_llm=False)

    assert len(ids) == len(build_scenario())
    assert universe_path.exists()
    universe_data = json.loads(universe_path.read_text(encoding="utf-8"))
    assert len(universe_data["funds"]) == 10

    for mid in ids:
        transcript = (out / f"{mid}.md").read_text(encoding="utf-8")
        assert transcript.startswith(f"# Meeting {mid}")
        assert "**Date:**" in transcript and "**Participants:**" in transcript
        assert len(transcript.split()) >= 400  # fallback floor

        gt = json.loads((out / f"{mid}.ground_truth.json").read_text(encoding="utf-8"))
        assert gt["meeting_id"] == mid
        # ground-truth facts round-trip through the typed Fact model
        for raw in gt["facts"]:
            Fact.model_validate(raw)
