"""CLI: ``python -m extraction`` runs LLM extraction over every transcript.

Writes ``data/extracted/<id>.facts.json`` (a JSON list of ontology Facts). Meeting metadata
(id/date) comes from the sibling ``.ground_truth.json`` header — only the *facts* are extracted
by the LLM. Already-extracted meetings are skipped unless ``--force``.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path

from common.llm import LLMClient
from common.logging import get_logger
from common.settings import DATA_DIR, TRANSCRIPTS_DIR, UNIVERSE_PATH, get_settings
from extraction.extract import Roster, extract_meeting

log = get_logger("extraction.cli")

EXTRACTED_DIR = DATA_DIR / "extracted"


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract bi-temporal facts from transcripts via Groq.")
    parser.add_argument("--force", action="store_true", help="re-extract even if output exists")
    parser.add_argument("--only", nargs="*", help="specific meeting ids (e.g. m001 m002)")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.has_groq:
        raise SystemExit("GROQ_API_KEY is required for extraction (no offline fallback).")
    client = LLMClient(settings)
    roster = Roster.load(UNIVERSE_PATH)
    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)

    transcripts = sorted(TRANSCRIPTS_DIR.glob("m*.md"))
    if args.only:
        transcripts = [t for t in transcripts if t.stem in set(args.only)]

    done = 0
    for path in transcripts:
        meeting_id = path.stem
        out = EXTRACTED_DIR / f"{meeting_id}.facts.json"
        if out.exists() and not args.force:
            continue
        meta = json.loads((TRANSCRIPTS_DIR / f"{meeting_id}.ground_truth.json").read_text("utf-8"))
        facts = extract_meeting(
            transcript=path.read_text(encoding="utf-8"),
            meeting_id=meeting_id,
            meeting_date=date.fromisoformat(meta["date"]),
            roster=roster,
            client=client,
        )
        out.write_text(
            json.dumps([f.model_dump(mode="json") for f in facts], indent=2), encoding="utf-8"
        )
        done += 1
        log.info("%s: extracted %d facts", meeting_id, len(facts))
        time.sleep(30)  # pace calls to stay under Groq free-tier TPM limits (~5k tokens/call)
    log.info("extraction complete: %d meetings processed, output in %s", done, EXTRACTED_DIR)


if __name__ == "__main__":
    main()
