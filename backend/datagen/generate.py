"""Renders transcript prose from planned meetings and writes the dataset to disk.

For each meeting we emit two files:
* ``<id>.md``            — a 600–1000 word transcript with a metadata header (date + participants),
* ``<id>.ground_truth.json`` — the authoritative typed facts (derived from the plan, not the prose).

Prose comes from an open-source LLM via Groq when ``GROQ_API_KEY`` is set; otherwise a deterministic
template fallback runs so the pipeline and tests work fully offline. Ground truth is identical either way.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from common.llm import LLMClient
from common.logging import get_logger
from common.settings import get_settings
from graph.ontology import FirmKind

from datagen.models import GroundTruth, MeetingPlan, Universe
from datagen.scenario import _SWITCHES, _Builder, build_scenario

log = get_logger("datagen.generate")

_SYSTEM = (
    "You write realistic private-markets fundraising meeting transcripts between LPs (allocators) "
    "and GPs (fund managers). Use authentic institutional vocabulary: appetite, mandate, re-up, "
    "co-invest, secondaries, soft-circle, DPI, vintage, IC (investment committee), allocation, "
    "commitment. Natural back-and-forth dialogue, speaker-labelled. Do not invent facts that "
    "contradict the required facts; weave every required fact in naturally."
)


class _EmployerResolver:
    """Resolves each person's employing firm as of a given date (accounts for job switches)."""

    def __init__(self, seed: dict[str, str]) -> None:
        self._seed = seed
        self._switches = sorted(
            [(p, t, d) for p, _f, t, d, _n in _SWITCHES], key=lambda x: x[2]
        )

    def employer_of(self, pid: str, as_of: date) -> str:
        firm = self._seed.get(pid, "")
        for p, to_firm, d in self._switches:
            if p == pid and d <= as_of:
                firm = to_firm
        return firm


def _participant_lines(plan: MeetingPlan, universe: Universe, resolver: _EmployerResolver) -> str:
    idx = universe.by_id()
    lines = []
    for pid in plan.participant_ids:
        person = idx[pid]
        firm = idx[resolver.employer_of(pid, plan.date)]
        lines.append(f"- {person.name} — {person.role or 'participant'}, {firm.name} "
                     f"({firm.kind.value})")
    return "\n".join(lines)


def _metadata_header(plan: MeetingPlan, universe: Universe, resolver: _EmployerResolver) -> str:
    idx = universe.by_id()
    parts = ", ".join(
        f"{idx[pid].name} ({idx[resolver.employer_of(pid, plan.date)].name})"
        for pid in plan.participant_ids
    )
    return (
        f"# Meeting {plan.id}: {plan.title}\n\n"
        f"**Date:** {plan.date.isoformat()}  \n"
        f"**Participants:** {parts}\n\n"
        f"---\n"
    )


def _llm_prompt(plan: MeetingPlan, universe: Universe, resolver: _EmployerResolver) -> str:
    required = "\n".join(f"- {fi.claim}" for fi in plan.facts
                         if fi.relation.value not in {"ATTENDED"})
    points = "\n".join(f"- {tp}" for tp in plan.talking_points) or "- (general catch-up)"
    return (
        f"Write a 600-1000 word meeting transcript.\n\n"
        f"Meeting: {plan.title}\nDate: {plan.date.isoformat()}\n\n"
        f"Participants:\n{_participant_lines(plan, universe, resolver)}\n\n"
        f"Talking points:\n{points}\n\n"
        f"REQUIRED FACTS (must all appear naturally, stated clearly enough to extract):\n{required}\n\n"
        f"Write only the transcript body (speaker-labelled dialogue). Do not repeat the header."
    )


def _fallback_transcript(plan: MeetingPlan, universe: Universe, resolver: _EmployerResolver) -> str:
    """Deterministic ~600-word transcript used when no LLM is available."""
    idx = universe.by_id()
    speakers = [idx[pid] for pid in plan.participant_ids]
    primary = speakers[0].name if speakers else "Chair"
    second = speakers[1].name if len(speakers) > 1 else primary
    claims = [fi.claim for fi in plan.facts if fi.relation.value != "ATTENDED"]

    paras: list[str] = []
    paras.append(
        f"{primary}: Thanks everyone for making time today. As a reminder this is our session on "
        f"\"{plan.title}\". Let me set the context before we get into specifics.")
    paras.append(
        f"{second}: Appreciated. From our side we wanted to use this meeting to align on where "
        f"things stand and make sure the record is clear on next steps, allocation appetite, and "
        f"commitment status across the relationship.")
    for i, claim in enumerate(claims):
        sp = speakers[i % len(speakers)].name if speakers else primary
        paras.append(
            f"{sp}: On the substantive point — {claim}. I want that captured accurately for the IC "
            f"file, because it materially affects how we think about pacing, vintage diversification "
            f"and the re-up calculus going forward.")
        other = speakers[(i + 1) % len(speakers)].name if speakers else second
        paras.append(
            f"{other}: Understood, and that's consistent with our read. We'll reflect it in the "
            f"deal memo. It has implications for co-invest capacity and how we sequence the "
            f"secondaries and primary allocations this vintage.")
    for tp in plan.talking_points:
        paras.append(
            f"{primary}: One more item — {tp}. We should note that against the broader mandate and "
            f"our DPI expectations for the strategy.")
    paras.append(
        f"{second}: Agreed. To summarise the actions: we align on the facts as discussed, circulate "
        f"the notes, and reconvene at the next touchpoint. Thank you all.")
    paras.append(
        f"{primary}: Perfect. That closes the meeting. We'll keep the appetite and commitment "
        f"record updated as the relationship progresses through the fundraise.")
    # Pad to a realistic length with varied analytical colour if short (fallback only).
    _COLOUR = [
        f"{primary}: On pacing, we're mindful of vintage-year diversification and keeping dry "
        f"powder for co-invest as the fundraise matures.",
        f"{second}: Fair point. Our LP base has been asking about DPI trajectory, so we're "
        f"leaning into distributions where the secondary market gives us optionality.",
        f"{primary}: We should also flag the re-up dynamics — existing relationships get first "
        f"look, and that shapes how we sequence new allocations against the mandate.",
        f"{second}: Agreed. On the macro, the rates backdrop is still driving how allocators "
        f"think about private credit spreads versus growth equity multiples this vintage.",
        f"{primary}: Let's keep the IC memo tight on the risk-return framing and make sure the "
        f"appetite and commitment record reflects exactly what was said here.",
        f"{second}: Understood. No other changes to appetite, mandate, or commitment stage beyond "
        f"what we've captured; we'll circulate notes and reconvene on the agreed cadence.",
    ]
    i = 0
    while len(" ".join(paras).split()) < 600:
        paras.insert(len(paras) - 2, _COLOUR[i % len(_COLOUR)])
        i += 1
    return "\n\n".join(paras)


def render_transcript(plan: MeetingPlan, universe: Universe, resolver: _EmployerResolver,
                      client: LLMClient | None) -> str:
    header = _metadata_header(plan, universe, resolver)
    if client is not None:
        try:
            body = client.complete(
                _llm_prompt(plan, universe, resolver),
                model=get_settings().gen_model,
                system=_SYSTEM,
                max_tokens=2000,
                temperature=0.8,
            )
            return header + "\n" + body.strip() + "\n"
        except Exception as exc:  # pragma: no cover - network dependent
            log.warning("LLM generation failed for %s (%s); using fallback", plan.id, exc)
    return header + "\n" + _fallback_transcript(plan, universe, resolver) + "\n"


def build_dataset(out_dir: Path, universe_path: Path, use_llm: bool | None = None) -> list[str]:
    """Generate universe.json + all transcripts and ground-truth files. Returns meeting ids."""
    builder = _Builder()
    universe = builder.universe
    resolver = _EmployerResolver(builder.seed_employment)
    plans = build_scenario()

    settings = get_settings()
    if use_llm is None:
        use_llm = settings.has_groq
    client = LLMClient(settings) if use_llm else None
    log.info("generating %d meetings (llm=%s)", len(plans), bool(client))

    out_dir.mkdir(parents=True, exist_ok=True)
    universe_path.parent.mkdir(parents=True, exist_ok=True)
    universe_path.write_text(universe.model_dump_json(indent=2), encoding="utf-8")

    ids: list[str] = []
    for plan in plans:
        transcript = render_transcript(plan, universe, resolver, client)
        (out_dir / f"{plan.id}.md").write_text(transcript, encoding="utf-8")
        gt = GroundTruth(
            meeting_id=plan.id, date=plan.date, title=plan.title,
            participant_ids=plan.participant_ids, scenario_tags=plan.scenario_tags,
            facts=plan.ground_truth_facts(),
        )
        (out_dir / f"{plan.id}.ground_truth.json").write_text(
            gt.model_dump_json(indent=2), encoding="utf-8")
        ids.append(plan.id)
    log.info("wrote %d transcripts to %s", len(ids), out_dir)
    return ids
