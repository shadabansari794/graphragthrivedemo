"""CLI: ``python -m graph`` loads extracted facts into Neo4j + the review queue, chronologically.

Idempotent: wipes fact edges and pending review items, keeps universe nodes, replays every
``data/extracted/*.facts.json`` in meeting-date order so supersession works.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from common.logging import get_logger
from common.settings import DATA_DIR, TRANSCRIPTS_DIR, UNIVERSE_PATH
from extraction.extract import Roster
from graph.ontology import Fact
from graph.review import ReviewQueue
from graph.store import GraphStore
from graph.temporal import Action

log = get_logger("graph.cli")

EXTRACTED_DIR = DATA_DIR / "extracted"


def main() -> None:
    parser = argparse.ArgumentParser(description="Load extracted facts into Neo4j.")
    parser.add_argument("--keep", action="store_true", help="do not wipe existing edges first")
    args = parser.parse_args()

    roster = Roster.load(UNIVERSE_PATH)
    store = GraphStore()
    queue = ReviewQueue()
    store.init_schema()
    queue.init_schema()
    store.load_universe(UNIVERSE_PATH)
    if not args.keep:
        store.wipe_facts()
        queue.clear()

    # Replay chronologically: sort meetings by date, facts within a meeting by valid_from.
    meetings = []
    for path in sorted(EXTRACTED_DIR.glob("m*.facts.json")):
        meta = json.loads(
            (TRANSCRIPTS_DIR / f"{path.stem.removesuffix('.facts')}.ground_truth.json")
            .read_text("utf-8")
        )
        facts = [Fact.model_validate(f) for f in json.loads(path.read_text("utf-8"))]
        meetings.append((meta["date"], meta["meeting_id"], meta["title"], facts))
    meetings.sort()

    tally: Counter[str] = Counter()
    for mdate, mid, title, facts in meetings:
        store.upsert_meeting(mid, __import__("datetime").date.fromisoformat(mdate), title)
        for fact in sorted(facts, key=lambda f: f.valid_from):
            action, detail = store.apply_fact(fact)
            tally[action.value] += 1
            if action in (Action.REVIEW_LOW_CONFIDENCE, Action.REVIEW_CONTRADICTION):
                subj = roster.by_id.get(fact.subject_id, (None, fact.subject_id))[1]
                obj = roster.by_id.get(fact.object_id, (None, fact.object_id))[1]
                queue.add(fact, subj, obj,
                          contradiction=action is Action.REVIEW_CONTRADICTION, detail=detail)

    store.close()
    log.info("load complete: %s", dict(tally))


if __name__ == "__main__":
    main()
