"""LP→fund allocation recommendations, scored from currently-valid graph facts.

total = 0.5*appetite_match + 0.3*historical_pattern + 0.2*relationship_warmth
Every component cites the fact edges (meeting id + date + quote) it was derived from, honouring
the project rule that answers cite source meetings.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from common.logging import get_logger
from graph.store import GraphStore

log = get_logger("alloc")

_APPETITE_SCORE = {"none": 0.0, "low": 0.25, "moderate": 0.6, "high": 1.0}
_STAGE_WEIGHT = {"considering": 0.25, "soft-circled": 0.5, "committed": 0.85, "closed": 1.0}
_WEIGHTS = (0.5, 0.3, 0.2)


def _citation(r: dict) -> dict:
    return {"meeting_id": r["mid"], "date": r["mdate"], "quote": (r["quote"] or "")[:200]}


class AllocationScorer:
    def __init__(self, store: GraphStore) -> None:
        self.store = store

    def recommend(self, strategy_id: str, geography_id: str, fund_size_musd: float,
                  today: date | None = None) -> list[dict[str, Any]]:
        today = today or date(2025, 12, 31)  # dataset horizon
        recs = []
        for lp in self.store.lp_firms():
            rows = self.store.facts_for_entities([lp["id"]], as_of=None)
            open_rows = [r for r in rows if r["vt"] is None]

            appetite, appetite_expl = self._appetite(open_rows, lp["id"], strategy_id, geography_id)
            pattern, pattern_expl = self._pattern(rows, lp["id"], strategy_id, geography_id)
            warmth, warmth_expl = self._warmth(rows, today)

            total = _WEIGHTS[0] * appetite + _WEIGHTS[1] * pattern + _WEIGHTS[2] * warmth
            explanations = [e for e in (appetite_expl, pattern_expl, warmth_expl) if e]
            recs.append({
                "lp_id": lp["id"], "lp_name": lp["name"],
                "total_score": round(total, 2),
                "breakdown": {
                    "appetite_match": round(appetite, 2),
                    "historical_pattern": round(pattern, 2),
                    "relationship_warmth": round(warmth, 2),
                },
                "explanations": explanations,
            })
        recs.sort(key=lambda r: r["total_score"], reverse=True)
        return recs

    def _appetite(self, open_rows: list[dict], lp_id: str, strategy_id: str,
                  geography_id: str) -> tuple[float, dict | None]:
        strat = [r for r in open_rows if r["rel"] == "HAS_APPETITE_FOR"
                 and r["sid"] == lp_id and r["oid"] == strategy_id]
        geo = [r for r in open_rows if r["rel"] == "HAS_APPETITE_FOR"
               and r["sid"] == lp_id and r["oid"] == geography_id]
        s = _APPETITE_SCORE.get(strat[0]["appetite"], 0.0) if strat else 0.0
        g = _APPETITE_SCORE.get(geo[0]["appetite"], 0.0) if geo else 0.0
        score = 0.65 * s + 0.35 * g if (strat or geo) else 0.0
        cited = strat + geo
        if not cited:
            return score, None
        parts = []
        if strat:
            parts.append(f"current appetite for {strat[0]['oname']}: {strat[0]['appetite']}")
        if geo:
            parts.append(f"appetite for {geo[0]['oname']}: {geo[0]['appetite']}")
        return score, {"text": "Appetite match — " + "; ".join(parts) + ".",
                       "citations": [_citation(r) for r in cited[:3]]}

    def _pattern(self, rows: list[dict], lp_id: str, strategy_id: str,
                 geography_id: str) -> tuple[float, dict | None]:
        commits = [r for r in rows if r["rel"] == "COMMITTED_TO" and r["sid"] == lp_id]
        if not commits:
            return 0.0, None
        # which committed funds focus on the requested strategy/geography?
        fund_ids = list({r["oid"] for r in commits})
        fund_rows = self.store.facts_for_entities(fund_ids, as_of=None)
        aligned_funds = {
            r["sid"] for r in fund_rows
            if r["rel"] == "FOCUSES_ON" and r["oid"] in (strategy_id, geography_id)
        }
        aligned = [r for r in commits if r["oid"] in aligned_funds]
        if not aligned:
            return 0.0, None
        best = max(_STAGE_WEIGHT.get(r["stage"] or "", 0.0) for r in aligned)
        score = min(1.0, best * (0.7 + 0.15 * len(aligned)))
        names = sorted({r["oname"] for r in aligned})
        return score, {
            "text": f"Historical pattern — prior commitment(s) to aligned fund(s): "
                    f"{', '.join(f'{n}' for n in names)}.",
            "citations": [_citation(r) for r in aligned[:3]],
        }

    def _warmth(self, rows: list[dict], today: date) -> tuple[float, dict | None]:
        dated = [r for r in rows if r.get("mdate")]
        if not dated:
            return 0.0, None
        latest = max(dated, key=lambda r: r["mdate"])
        days = (today - date.fromisoformat(latest["mdate"])).days
        score = max(0.0, min(1.0, 1.0 - days / 365))
        n_meetings = len({r["mid"] for r in dated})
        score = min(1.0, score * (0.8 + 0.05 * n_meetings))
        return score, {
            "text": f"Relationship warmth — {n_meetings} sourced meeting(s); most recent "
                    f"{latest['mdate']} ({days} days before horizon).",
            "citations": [_citation(latest)],
        }
