"""LLM fact extraction: one meeting transcript → validated bi-temporal Facts.

The prompt carries the canonical entity roster (ids + names + aliases) so the model resolves
mentions to ids itself; anything it emits with an unknown id is dropped (and logged) rather than
guessed at. ``valid_from`` defaults to the meeting date; the model may override it when the
transcript states an explicit effective date ("as of March", "since 2022").
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

from common.llm import LLMClient
from common.logging import get_logger
from extraction.models import EXTRACTION_SCHEMA, RawExtraction
from graph.ontology import Fact, NodeLabel, RelationType

log = get_logger("extraction")

_SYSTEM = (
    "You are a precise information-extraction engine for private-markets fundraising meetings "
    "between LPs (allocators) and GPs (fund managers). You only output facts explicitly supported "
    "by the transcript, each with a verbatim supporting quote."
)

# Which node labels each relation connects, for validation and for Fact construction.
_RELATION_ENDPOINTS: dict[RelationType, tuple[set[NodeLabel], set[NodeLabel]]] = {
    RelationType.WORKS_AT: ({NodeLabel.PERSON}, {NodeLabel.FIRM}),
    RelationType.MANAGES: ({NodeLabel.FIRM}, {NodeLabel.FUND}),
    RelationType.FOCUSES_ON: ({NodeLabel.FUND}, {NodeLabel.STRATEGY, NodeLabel.GEOGRAPHY}),
    RelationType.HAS_APPETITE_FOR: ({NodeLabel.FIRM}, {NodeLabel.STRATEGY, NodeLabel.GEOGRAPHY}),
    RelationType.COMMITTED_TO: ({NodeLabel.FIRM}, {NodeLabel.FUND}),
}


class Roster:
    """Universe lookup: id → (label, name); built once from universe.json."""

    def __init__(self, universe: dict[str, Any]) -> None:
        self.by_id: dict[str, tuple[NodeLabel, str]] = {}
        for key, label in [
            ("people", NodeLabel.PERSON),
            ("firms", NodeLabel.FIRM),
            ("funds", NodeLabel.FUND),
            ("strategies", NodeLabel.STRATEGY),
            ("geographies", NodeLabel.GEOGRAPHY),
        ]:
            for ent in universe.get(key, []):
                self.by_id[ent["id"]] = (label, ent.get("name", ent["id"]))
        self._universe = universe

    @classmethod
    def load(cls, universe_path: Path) -> "Roster":
        return cls(json.loads(universe_path.read_text(encoding="utf-8")))

    def prompt_block(self) -> str:
        """Compact roster the LLM resolves mentions against."""
        lines: list[str] = []
        u = self._universe
        for p in u["people"]:
            lines.append(f"person {p['id']} = {p['name']}")
        for f in u["firms"]:
            lines.append(f"firm {f['id']} = {f['name']} ({f['kind']})")
        for f in u["funds"]:
            names = " / ".join([f["name"], *f.get("aliases", [])])
            lines.append(f"fund {f['id']} = {names}")
        for s in u["strategies"]:
            names = " / ".join([s["name"], *s.get("aliases", [])])
            lines.append(f"strategy {s['id']} = {names}")
        for g in u["geographies"]:
            names = " / ".join([g["name"], *g.get("aliases", [])])
            lines.append(f"geography {g['id']} = {names}")
        return "\n".join(lines)


def _prompt(transcript: str, meeting_date: date, roster: Roster) -> str:
    return f"""Extract every explicitly-stated fact from this LP/GP meeting transcript.

Allowed relations (subject → object):
- WORKS_AT: person → firm
- MANAGES: GP firm → fund
- FOCUSES_ON: fund → strategy or geography
- HAS_APPETITE_FOR: LP firm → strategy or geography (must set "appetite": none|low|moderate|high)
- COMMITTED_TO: LP firm → fund (must set "stage": considering|soft-circled|committed|closed)

Canonical entity ids — use EXACTLY these ids for subject_id/object_id, resolving any name or alias:
{roster.prompt_block()}

Rules:
- Only facts the transcript explicitly supports. "quote" must be a short verbatim excerpt.
- The meeting happened on {meeting_date.isoformat()}. valid_from defaults to that date; set it only
  if the transcript names a different effective date (e.g. a commitment made "back in 2022").
- confidence in [0,1]: 0.95+ for plainly stated facts, lower for hedged/ambiguous ones
  ("we might", "leaning towards", secondhand reports).
- Do not invent entities. If a mention resolves to no roster id, skip that fact.

Transcript:
{transcript}"""


def extract_meeting(
    transcript: str,
    meeting_id: str,
    meeting_date: date,
    roster: Roster,
    client: LLMClient,
) -> list[Fact]:
    """Run LLM extraction over one transcript and return validated Facts (invalid rows dropped)."""
    payload = client.structured(
        _prompt(transcript, meeting_date, roster),
        tool_name="record_facts",
        tool_description="Record every extracted fact from the meeting transcript.",
        input_schema=EXTRACTION_SCHEMA,
        system=_SYSTEM,
        max_tokens=8000,  # fact-dense transcripts overflow 4096 and truncate the tool call
    )
    raw = RawExtraction.model_validate(payload)

    facts: list[Fact] = []
    for rf in raw.facts:
        endpoints = _RELATION_ENDPOINTS[rf.relation]
        subj = roster.by_id.get(rf.subject_id)
        obj = roster.by_id.get(rf.object_id)
        if subj is None or obj is None:
            log.warning("%s: dropped fact with unknown id(s) %s -> %s", meeting_id, rf.subject_id, rf.object_id)
            continue
        if subj[0] not in endpoints[0] or obj[0] not in endpoints[1]:
            log.warning(
                "%s: dropped %s with wrong endpoint labels %s(%s) -> %s(%s)",
                meeting_id, rf.relation.value, rf.subject_id, subj[0].value, rf.object_id, obj[0].value,
            )
            continue
        try:
            facts.append(
                Fact(
                    relation=rf.relation,
                    subject_id=rf.subject_id,
                    subject_label=subj[0],
                    object_id=rf.object_id,
                    object_label=obj[0],
                    stage=rf.stage,
                    appetite=rf.appetite,
                    valid_from=rf.valid_from or meeting_date,
                    valid_to=None,
                    extracted_from_meeting_id=meeting_id,
                    extracted_at=datetime.combine(meeting_date, datetime.min.time()),
                    confidence=rf.confidence,
                    source_quote=rf.quote.strip()[:500],
                )
            )
        except ValueError as exc:  # missing stage/appetite etc.
            log.warning("%s: dropped invalid fact (%s)", meeting_id, exc)
    return facts
