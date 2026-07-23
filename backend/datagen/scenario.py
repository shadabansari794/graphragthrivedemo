"""Authors the 12-month meeting scenario with deliberate temporal evolution.

Everything here is deterministic. The scenario encodes, as typed ``FactIntent``s attached to dated
meetings:

* **5 LPs whose appetite changes** over the year (≥4 required),
* **3 people who switch firms** (WORKS_AT invalidation),
* **6 commitments** that progress considering → soft-circled → committed → closed,
* **3 direct contradictions** between meetings (flagged for the review queue in Phase 3).

Structural facts (MANAGES, FOCUSES_ON) are asserted exactly once; WORKS_AT is asserted at each
person's first appearance and again at each switch; ATTENDED is derived automatically for every
participant once meeting ids are assigned.
"""
from __future__ import annotations

from datetime import date

from graph.ontology import (
    AppetiteLevel,
    CommitmentStage,
    NodeLabel,
    RelationType,
)

from datagen.models import FactIntent, MeetingPlan
from datagen.universe import FUNDS, build_universe

# --------------------------------------------------------------------------- intent helpers


def _works_at(pid: str, firm_id: str, claim: str) -> FactIntent:
    return FactIntent(relation=RelationType.WORKS_AT, subject_id=pid, subject_label=NodeLabel.PERSON,
                      object_id=firm_id, object_label=NodeLabel.FIRM, claim=claim)


def _appetite(firm_id: str, target_id: str, target_label: NodeLabel,
              level: AppetiteLevel, claim: str) -> FactIntent:
    return FactIntent(relation=RelationType.HAS_APPETITE_FOR, subject_id=firm_id,
                      subject_label=NodeLabel.FIRM, object_id=target_id, object_label=target_label,
                      appetite=level, claim=claim)


def _committed(lp_id: str, fund_id: str, stage: CommitmentStage, claim: str) -> FactIntent:
    return FactIntent(relation=RelationType.COMMITTED_TO, subject_id=lp_id,
                      subject_label=NodeLabel.FIRM, object_id=fund_id, object_label=NodeLabel.FUND,
                      stage=stage, claim=claim)


def _manages(gp_id: str, fund_id: str, claim: str) -> FactIntent:
    return FactIntent(relation=RelationType.MANAGES, subject_id=gp_id, subject_label=NodeLabel.FIRM,
                      object_id=fund_id, object_label=NodeLabel.FUND, claim=claim)


def _focuses(fund_id: str, target_id: str, target_label: NodeLabel, claim: str) -> FactIntent:
    return FactIntent(relation=RelationType.FOCUSES_ON, subject_id=fund_id,
                      subject_label=NodeLabel.FUND, object_id=target_id, object_label=target_label,
                      claim=claim)


def _introduced_by(lp_id: str, gp_id: str, claim: str) -> FactIntent:
    return FactIntent(relation=RelationType.INTRODUCED_BY, subject_id=lp_id,
                      subject_label=NodeLabel.FIRM, object_id=gp_id, object_label=NodeLabel.FIRM,
                      claim=claim)


_STAGE_VERB = {
    CommitmentStage.CONSIDERING: "is actively considering",
    CommitmentStage.SOFT_CIRCLED: "has soft-circled",
    CommitmentStage.COMMITTED: "has committed to",
    CommitmentStage.CLOSED: "has closed its commitment to",
}

# --------------------------------------------------------------------------- thread specs

# (lp_id, lp_people, fund_id, gp_id, gp_people, [(date, stage), ...])
_COMMITMENT_THREADS = [
    ("firm-meridian", ["p-rob-chen", "p-anita-rao"], "fund-arclight-credit-iii",
     "firm-arclight", ["p-helen-zhou", "p-marcus-tan"],
     [(date(2025, 2, 4), CommitmentStage.CONSIDERING),
      (date(2025, 4, 15), CommitmentStage.SOFT_CIRCLED),
      (date(2025, 6, 10), CommitmentStage.COMMITTED),
      (date(2025, 9, 9), CommitmentStage.CLOSED)]),
    ("firm-tancred", ["p-yusuf-idris", "p-mei-lin"], "fund-terrafirma-infra-ii",
     "firm-terrafirma", ["p-sophia-reyes"],
     [(date(2025, 2, 18), CommitmentStage.CONSIDERING),
      (date(2025, 5, 6), CommitmentStage.SOFT_CIRCLED),
      (date(2025, 7, 15), CommitmentStage.COMMITTED),
      (date(2025, 10, 14), CommitmentStage.CLOSED)]),
    ("firm-harborline", ["p-david-okafor"], "fund-summit-growth-ii",
     "firm-summit-peak", ["p-olivia-ng", "p-ben-carter"],
     [(date(2025, 3, 4), CommitmentStage.CONSIDERING),
      (date(2025, 5, 20), CommitmentStage.SOFT_CIRCLED),
      (date(2025, 8, 5), CommitmentStage.COMMITTED),
      (date(2025, 11, 4), CommitmentStage.CLOSED)]),
    ("firm-cedargrove", ["p-priya-nair", "p-tomás-vidal"], "fund-stormpetrel-sec-iv",
     "firm-stormpetrel", ["p-claire-dubois", "p-henry-adler"],
     [(date(2025, 1, 21), CommitmentStage.CONSIDERING),
      (date(2025, 4, 8), CommitmentStage.SOFT_CIRCLED),
      (date(2025, 6, 24), CommitmentStage.COMMITTED),
      (date(2025, 9, 23), CommitmentStage.CLOSED)]),
    ("firm-kestrel", ["p-laura-mensah", "p-sanjay-gupta"], "fund-banyan-growth-iii",
     "firm-banyan", ["p-raj-patel", "p-nadia-hassan"],
     [(date(2025, 3, 18), CommitmentStage.CONSIDERING),
      (date(2025, 6, 3), CommitmentStage.SOFT_CIRCLED),
      (date(2025, 8, 19), CommitmentStage.COMMITTED),
      (date(2025, 11, 18), CommitmentStage.CLOSED)]),
    ("firm-northwind", ["p-arjun-mehta"], "fund-indus-venture-ii",
     "firm-indus-vale", ["p-vikram-shah"],
     [(date(2025, 2, 25), CommitmentStage.CONSIDERING),
      (date(2025, 5, 13), CommitmentStage.SOFT_CIRCLED),
      (date(2025, 7, 29), CommitmentStage.COMMITTED),
      (date(2025, 10, 28), CommitmentStage.CLOSED)]),
]

# (lp_id, lp_person, target_id, target_label, [(date, level, note), ...])
_APPETITE_THREADS = [
    ("firm-meridian", "p-anita-rao", "strat-asia-private-credit", NodeLabel.STRATEGY,
     [(date(2025, 1, 14), AppetiteLevel.HIGH, "strong conviction, targeting new allocations"),
      (date(2025, 8, 12), AppetiteLevel.LOW, "book is now full post-Arclight; pulling back")]),
    ("firm-tancred", "p-mei-lin", "strat-china-buyout", NodeLabel.STRATEGY,
     [(date(2025, 1, 28), AppetiteLevel.HIGH, "over-weighting China control deals for the vintage"),
      (date(2025, 6, 17), AppetiteLevel.LOW, "cooling on China buyout amid policy uncertainty")]),
    ("firm-cedargrove", "p-priya-nair", "strat-secondaries", NodeLabel.STRATEGY,
     [(date(2025, 1, 21), AppetiteLevel.LOW, "secondaries not a near-term priority"),
      (date(2025, 5, 27), AppetiteLevel.HIGH, "pivoting hard into secondaries for liquidity")]),
    ("firm-lumen", "p-siti-rahman", "strat-sea-growth-equity", NodeLabel.STRATEGY,
     [(date(2025, 2, 11), AppetiteLevel.HIGH, "SEA growth is our top thematic overweight"),
      (date(2025, 7, 8), AppetiteLevel.NONE, "pausing all SEA growth deployment this cycle")]),
    ("firm-goldreef", "p-farah-aziz", "strat-climate-infra", NodeLabel.STRATEGY,
     [(date(2025, 3, 11), AppetiteLevel.MODERATE, "exploring climate infra selectively"),
      (date(2025, 9, 16), AppetiteLevel.HIGH, "climate infra now a board-level mandate")]),
]

# also a Tancred pivot into infra debt (adds texture; supports the infra commitment thread)
_APPETITE_EXTRA = [
    ("firm-tancred", "p-yusuf-idris", "strat-infra-debt", NodeLabel.STRATEGY,
     date(2025, 4, 22), AppetiteLevel.HIGH, "rotating the freed-up China budget into Asia infra debt"),
]

# (person, from_firm, to_firm, date, note)
_SWITCHES = [
    ("p-isabelle-moreau", "firm-kestrel", "firm-summit-peak", date(2025, 5, 2),
     "joins Summit Peak's IR team from Kestrel"),
    ("p-george-frost", "firm-vantage-endow", "firm-kestrel", date(2025, 6, 19),
     "leaves Vantage to become a partner at Kestrel FoF"),
    ("p-marcus-tan", "firm-arclight", "firm-brightstraits", date(2025, 8, 26),
     "departs Arclight IR to lead fundraising at Bright Straits"),
]

# Contradiction pairs: (tag, meetingA spec, meetingB spec). Each spec = dict of fields.
# Modelled so contradiction detection (Phase 3) must flag the second as conflicting with the first.
_CONTRADICTIONS = [
    {
        "tag": "contradiction-blackpine-china",
        "a": dict(d=date(2025, 5, 5), lp="firm-blackpine", lp_people=["p-grace-wong"],
                  gp="firm-jadewater", gp_people=["p-lily-huang"],
                  title="Jadewater × Blackpine — China Buyout V pitch",
                  fact=_appetite("firm-blackpine", "strat-china-buyout", NodeLabel.STRATEGY,
                                 AppetiteLevel.HIGH,
                                 "Blackpine signalled strong appetite for China buyout exposure")),
        "b": dict(d=date(2025, 5, 12), lp="firm-blackpine", lp_people=["p-grace-wong"],
                  gp="firm-arclight", gp_people=["p-helen-zhou"],
                  title="Arclight × Blackpine — portfolio review",
                  fact=_appetite("firm-blackpine", "strat-china-buyout", NodeLabel.STRATEGY,
                                 AppetiteLevel.NONE,
                                 "Blackpine stated it is exiting China and has no appetite for "
                                 "China buyout")),
    },
    {
        "tag": "contradiction-southbank-commit",
        "a": dict(d=date(2025, 7, 1), lp="firm-southbank", lp_people=["p-emma-clarke"],
                  gp="firm-jadewater", gp_people=["p-lily-huang"],
                  title="Jadewater × Southbank — Buyout V closing call",
                  fact=_committed("firm-southbank", "fund-jadewater-buyout-v",
                                  CommitmentStage.COMMITTED,
                                  "Southbank confirmed it has committed to Jadewater China "
                                  "Buyout V")),
        "b": dict(d=date(2025, 7, 7), lp="firm-southbank", lp_people=["p-emma-clarke"],
                  gp="firm-jadewater", gp_people=["p-lily-huang"],
                  title="Jadewater × Southbank — IC follow-up",
                  fact=_committed("firm-southbank", "fund-jadewater-buyout-v",
                                  CommitmentStage.CONSIDERING,
                                  "Southbank walked it back — still only considering Buyout V, no "
                                  "commitment made")),
    },
    {
        "tag": "contradiction-vantage-secondaries",
        "a": dict(d=date(2025, 6, 10), lp="firm-vantage-endow", lp_people=["p-michael-brandt"],
                  gp="firm-stormpetrel", gp_people=["p-claire-dubois"],
                  title="Storm Petrel × Vantage — secondaries intro",
                  fact=_appetite("firm-vantage-endow", "strat-secondaries", NodeLabel.STRATEGY,
                                 AppetiteLevel.HIGH,
                                 "Vantage expressed high appetite for secondaries this cycle")),
        "b": dict(d=date(2025, 6, 16), lp="firm-vantage-endow", lp_people=["p-michael-brandt"],
                  gp="firm-kestrel", gp_people=["p-laura-mensah"],
                  title="Kestrel × Vantage — allocation planning",
                  fact=_appetite("firm-vantage-endow", "strat-secondaries", NodeLabel.STRATEGY,
                                 AppetiteLevel.NONE,
                                 "Vantage has ruled out secondaries entirely for this cycle")),
    },
]

# Filler check-in meetings (stable relationship warmth; assert nothing that evolves).
# The first two also establish switchers at their *seed* firms before they move, so the WORKS_AT
# invalidation has a genuine prior edge to close.
_FILLERS = [
    (date(2025, 2, 6), "firm-kestrel", ["p-laura-mensah", "p-isabelle-moreau"],
     "firm-banyan", ["p-nadia-hassan"], "Placement agent introduction"),
    (date(2025, 2, 20), "firm-vantage-endow", ["p-michael-brandt", "p-george-frost"],
     "firm-stormpetrel", ["p-henry-adler"], "Senior advisor onboarding review"),
    (date(2025, 1, 9), "firm-meridian", ["p-rob-chen"], "firm-arclight", ["p-marcus-tan"],
     "Annual relationship check-in"),
    (date(2025, 3, 27), "firm-kestrel", ["p-sanjay-gupta"], "firm-summit-peak", ["p-ben-carter"],
     "Quarterly manager update"),
    (date(2025, 10, 2), "firm-harborline", ["p-david-okafor"], "firm-terrafirma", ["p-sophia-reyes"],
     "Co-invest pipeline catch-up"),
    (date(2025, 12, 3), "firm-northwind", ["p-arjun-mehta"], "firm-indus-vale", ["p-vikram-shah"],
     "Year-end portfolio review"),
]


# --------------------------------------------------------------------------- builder


class _Builder:
    def __init__(self) -> None:
        self.universe, self.seed_employment = build_universe()
        self.fund_by_id = {f.id: f for f in FUNDS}
        self._structural_emitted: set[tuple] = set()
        self._plans: list[MeetingPlan] = []

    def _structural_for_fund(self, fund_id: str) -> list[FactIntent]:
        """MANAGES + FOCUSES_ON for a fund, emitted only the first time the fund is referenced."""
        out: list[FactIntent] = []
        fund = self.fund_by_id[fund_id]
        m_key = (RelationType.MANAGES, fund.gp_firm_id, fund_id)
        if m_key not in self._structural_emitted:
            self._structural_emitted.add(m_key)
            out.append(_manages(fund.gp_firm_id, fund_id,
                                f"{fund.name} is managed by its GP"))
        f_key = (RelationType.FOCUSES_ON, fund_id, fund.strategy_id)
        if f_key not in self._structural_emitted:
            self._structural_emitted.add(f_key)
            out.append(_focuses(fund_id, fund.strategy_id, NodeLabel.STRATEGY,
                                f"{fund.name} focuses on this strategy"))
        g_key = (RelationType.FOCUSES_ON, fund_id, fund.geography_id)
        if g_key not in self._structural_emitted:
            self._structural_emitted.add(g_key)
            out.append(_focuses(fund_id, fund.geography_id, NodeLabel.GEOGRAPHY,
                                f"{fund.name} focuses on this geography"))
        return out

    def _add(self, plan: MeetingPlan) -> None:
        self._plans.append(plan)

    def build(self) -> list[MeetingPlan]:
        self._build_commitments()
        self._build_appetites()
        self._build_switches()
        self._build_contradictions()
        self._build_fillers()
        return self._finalize()

    # -- thread builders --------------------------------------------------

    def _build_commitments(self) -> None:
        for lp, lp_people, fund_id, gp, gp_people, stages in _COMMITMENT_THREADS:
            fund = self.fund_by_id[fund_id]
            for i, (d, stage) in enumerate(stages):
                facts: list[FactIntent] = []
                if i == 0:
                    facts += self._structural_for_fund(fund_id)
                facts.append(_committed(
                    lp, fund_id, stage,
                    f"{self._firm_name(lp)} {_STAGE_VERB[stage]} {fund.name}"))
                self._add(MeetingPlan(
                    id=f"tmp-{lp}-{fund_id}-{i}", date=d,
                    title=f"{self._firm_name(gp)} × {self._firm_name(lp)} — "
                          f"{fund.name} ({stage.value})",
                    lp_firm_id=lp, gp_firm_id=gp,
                    participant_ids=lp_people + gp_people,
                    facts=facts,
                    talking_points=[
                        f"Stage of the {fund.name} commitment: {stage.value}",
                        f"Fund strategy: {self._strategy_name(fund.strategy_id)}",
                    ],
                    scenario_tags=["commitment-progression", f"stage-{stage.value}"],
                ))

    def _build_appetites(self) -> None:
        for lp, person, target_id, target_label, points in _APPETITE_THREADS:
            for i, (d, level, note) in enumerate(points):
                gp, gp_people = self._pitch_counterparty(target_id)
                self._add(MeetingPlan(
                    id=f"tmp-appetite-{lp}-{target_id}-{i}", date=d,
                    title=f"{self._firm_name(gp)} × {self._firm_name(lp)} — "
                          f"appetite review ({self._target_name(target_id, target_label)})",
                    lp_firm_id=lp, gp_firm_id=gp,
                    participant_ids=[person] + gp_people,
                    facts=[_appetite(lp, target_id, target_label, level,
                                     f"{self._firm_name(lp)} appetite for "
                                     f"{self._target_name(target_id, target_label)} is {level.value}"
                                     f" — {note}")],
                    talking_points=[note],
                    scenario_tags=["appetite-change"],
                ))
        for lp, person, target_id, target_label, d, level, note in _APPETITE_EXTRA:
            gp, gp_people = self._pitch_counterparty(target_id)
            self._add(MeetingPlan(
                id=f"tmp-appetite-extra-{lp}-{target_id}", date=d,
                title=f"{self._firm_name(gp)} × {self._firm_name(lp)} — new mandate discussion",
                lp_firm_id=lp, gp_firm_id=gp,
                participant_ids=[person] + gp_people,
                facts=[_appetite(lp, target_id, target_label, level,
                                 f"{self._firm_name(lp)} appetite for "
                                 f"{self._target_name(target_id, target_label)} is {level.value}"
                                 f" — {note}")],
                talking_points=[note],
                scenario_tags=["appetite-change"],
            ))

    def _build_switches(self) -> None:
        for person, from_firm, to_firm, d, note in _SWITCHES:
            self._add(MeetingPlan(
                id=f"tmp-switch-{person}", date=d,
                title=f"{self._person_name(person)} — new role at {self._firm_name(to_firm)}",
                lp_firm_id=to_firm if self._is_lp(to_firm) else from_firm,
                gp_firm_id=to_firm if not self._is_lp(to_firm) else from_firm,
                participant_ids=[person],
                facts=[_works_at(person, to_firm,
                                 f"{self._person_name(person)} {note}")],
                talking_points=[note,
                                f"Previously at {self._firm_name(from_firm)}"],
                scenario_tags=["person-switch"],
            ))

    def _build_contradictions(self) -> None:
        for pair in _CONTRADICTIONS:
            for side in ("a", "b"):
                spec = pair[side]
                fund_structural: list[FactIntent] = []
                fact = spec["fact"]
                if fact.relation is RelationType.COMMITTED_TO:
                    fund_structural = self._structural_for_fund(fact.object_id)
                self._add(MeetingPlan(
                    id=f"tmp-{pair['tag']}-{side}", date=spec["d"],
                    title=spec["title"],
                    lp_firm_id=spec["lp"], gp_firm_id=spec["gp"],
                    participant_ids=spec["lp_people"] + spec["gp_people"],
                    facts=fund_structural + [fact],
                    talking_points=[spec["fact"].claim],
                    scenario_tags=["contradiction", pair["tag"], f"contradiction-{side}"],
                ))

    def _build_fillers(self) -> None:
        for d, lp, lp_people, gp, gp_people, title in _FILLERS:
            self._add(MeetingPlan(
                id=f"tmp-filler-{lp}-{d.isoformat()}", date=d,
                title=f"{self._firm_name(gp)} × {self._firm_name(lp)} — {title}",
                lp_firm_id=lp, gp_firm_id=gp,
                participant_ids=lp_people + gp_people,
                facts=[],
                talking_points=[title, "No change to appetite or commitment stage"],
                scenario_tags=["relationship-warmth", "filler"],
            ))

    # -- finalize: sort, assign ids, derive WORKS_AT (first-appearance) + ATTENDED ----

    def _finalize(self) -> list[MeetingPlan]:
        self._plans.sort(key=lambda m: (m.date, m.title))
        seen_person: set[str] = set()
        switch_dates = {p: d for p, _f, _t, d, _n in _SWITCHES}
        for idx, plan in enumerate(self._plans, start=1):
            plan.id = f"m{idx:03d}"
            derived: list[FactIntent] = []
            for pid in plan.participant_ids:
                # WORKS_AT at first appearance, unless this meeting *is* the switch (which already
                # asserts the new employer) or occurs before a known switch (use seed employer).
                if pid not in seen_person and "person-switch" not in plan.scenario_tags:
                    firm_id = self.seed_employment[pid]
                    derived.append(_works_at(
                        pid, firm_id,
                        f"{self._person_name(pid)} works at {self._firm_name(firm_id)}"))
                seen_person.add(pid)
            # ATTENDED for every participant (object is this meeting).
            for pid in plan.participant_ids:
                derived.append(FactIntent(
                    relation=RelationType.ATTENDED, subject_id=pid, subject_label=NodeLabel.PERSON,
                    object_id=plan.id, object_label=NodeLabel.MEETING,
                    claim=f"{self._person_name(pid)} attended {plan.title}"))
            plan.facts = derived + plan.facts
        return self._plans

    # -- lookups ----------------------------------------------------------

    def _firm_name(self, fid: str) -> str:
        return self.universe.by_id()[fid].name

    def _person_name(self, pid: str) -> str:
        return self.universe.by_id()[pid].name

    def _strategy_name(self, sid: str) -> str:
        return self.universe.by_id()[sid].name

    def _target_name(self, tid: str, label: NodeLabel) -> str:
        return self.universe.by_id()[tid].name

    def _is_lp(self, firm_id: str) -> bool:
        from graph.ontology import FirmKind
        return self.universe.by_id()[firm_id].kind is FirmKind.LP

    def _pitch_counterparty(self, target_id: str) -> tuple[str, list[str]]:
        """Pick a plausible GP + IR person to host an appetite-review meeting for a strategy."""
        for fund in FUNDS:
            if fund.strategy_id == target_id:
                gp = fund.gp_firm_id
                gp_people = [p.id for p in self.universe.people
                             if self.seed_employment.get(p.id) == gp][:1]
                return gp, gp_people or ["p-helen-zhou"]
        return "firm-arclight", ["p-helen-zhou"]


def build_scenario() -> list[MeetingPlan]:
    """Return the full chronological list of planned meetings with ids assigned."""
    return _Builder().build()
