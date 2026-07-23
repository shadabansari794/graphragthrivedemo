"""CLI: ``python -m datagen`` generates the universe + 50 transcripts + ground truth.

Flags:
    --no-llm    force the offline template fallback (fast, deterministic, no API key needed)
    --out DIR   transcript output dir (default: backend/data/transcripts)
"""
from __future__ import annotations

import argparse

from common.settings import TRANSCRIPTS_DIR, UNIVERSE_PATH

from datagen.generate import build_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic LP/GP meeting transcripts.")
    parser.add_argument("--no-llm", action="store_true", help="use deterministic template fallback")
    parser.add_argument("--out", default=str(TRANSCRIPTS_DIR), help="output directory")
    parser.add_argument("--universe", default=str(UNIVERSE_PATH), help="universe.json path")
    args = parser.parse_args()

    from pathlib import Path

    ids = build_dataset(
        out_dir=Path(args.out),
        universe_path=Path(args.universe),
        use_llm=False if args.no_llm else None,
    )
    print(f"Generated {len(ids)} meetings: {ids[0]} .. {ids[-1]}")


if __name__ == "__main__":
    main()
