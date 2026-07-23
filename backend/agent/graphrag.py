"""Agentic GraphRAG: classify the question, retrieve typed facts from Neo4j, answer with citations.

Two LLM steps (both Groq):
1. ``structured()`` — pick a retrieval strategy, resolve mentioned entities to canonical ids,
   and pull an ``as_of`` date when the question is point-in-time.
2. ``complete()`` — compose the answer strictly from the retrieved fact rows, citing meetings.

Every fact row carries meeting provenance, so citations are built from the retrieval result —
the generator cannot cite a meeting the retriever didn't surface.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from common.llm import LLMClient
from common.logging import get_logger
from common.settings import UNIVERSE_PATH
from extraction.extract import Roster
from graph.store import GraphStore

log = get_logger("agent")

_CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "strategy": {
            "type": "string",
            "enum": ["point_in_time", "temporal_evolution", "semantic", "hybrid"],
        },
        "entity_ids": {"type": "array", "items": {"type": "string"}},
        "as_of": {"type": ["string", "null"]},
    },
    "required": ["strategy", "entity_ids"],
}

_ANSWER_SYSTEM = (
    "You are a private-markets intelligence analyst answering questions over a temporal knowledge "
    "graph built from LP/GP meeting transcripts. Answer ONLY from the facts provided. Every claim "
    "must cite its source meeting inline as [meeting_id, date]. If the facts cannot answer the "
    "question, say so plainly. Use markdown; bold key entities and stages."
)


def _fact_line(r: dict[str, Any]) -> str:
    extra = ""
    if r.get("stage"):
        extra = f" stage={r['stage']}"
    if r.get("appetite"):
        extra = f" appetite={r['appetite']}"
    vt = r["vt"] or "open"
    return (
        f"- {r['sname']} {r['rel']} {r['oname']}{extra} | valid {r['vf']} → {vt} "
        f"| source {r['mid']} ({r['mdate']}) | \"{(r['quote'] or '')[:140]}\""
    )


class GraphRAG:
    def __init__(self, store: GraphStore, client: LLMClient) -> None:
        self.store = store
        self.client = client
        self.roster = Roster.load(UNIVERSE_PATH)

    def answer(self, question: str) -> dict[str, Any]:
        plan = self._classify(question)
        strategy: str = plan.get("strategy", "hybrid")
        entity_ids = [e for e in plan.get("entity_ids", []) if e in self.roster.by_id]
        as_of = None
        if strategy == "point_in_time" and plan.get("as_of"):
            try:
                as_of = date.fromisoformat(plan["as_of"])
            except ValueError:
                pass

        if entity_ids:
            rows = self.store.facts_for_entities(entity_ids, as_of=as_of)
            if not rows:
                # fall back to full-history retrieval if the as_of filter emptied the result
                rows = self.store.facts_for_entities(entity_ids, as_of=None)
        else:
            rows = self.store.facts_all(limit=60)  # un-anchored (semantic) question
        rows = rows[:60]  # keep the generator prompt bounded

        if not rows:
            return {
                "answer": "I couldn't find any facts in the graph matching that question — try "
                          "naming a specific LP, GP, fund, or strategy.",
                "citations": [], "strategy_used": strategy,
                "subgraph": {"nodes": [], "edges": []},
            }

        facts_block = "\n".join(_fact_line(r) for r in rows)
        prompt = (
            f"Question: {question}\n\n"
            + (f"Answer as of {as_of.isoformat()}.\n" if as_of else "")
            + f"Facts from the knowledge graph (each with validity interval and source meeting):\n"
            f"{facts_block}\n\nAnswer the question."
        )
        answer = self.client.complete(prompt, system=_ANSWER_SYSTEM, temperature=0.2,
                                      max_tokens=1200)

        return {
            "answer": answer.strip(),
            "citations": self._citations(rows),
            "strategy_used": strategy,
            "subgraph": self._subgraph(rows),
        }

    # ------------------------------------------------------------------ helpers

    def _classify(self, question: str) -> dict[str, Any]:
        roster_block = "\n".join(
            f"{eid} = {name} ({label.value})" for eid, (label, name) in self.roster.by_id.items()
        )
        prompt = f"""Classify this question over a temporal LP/GP knowledge graph and resolve entities.

strategies:
- point_in_time: asks about state at a specific date ("as of March 2025") — set as_of (YYYY-MM-DD).
- temporal_evolution: asks how something changed over time.
- semantic: broad/thematic, no clear entity anchor.
- hybrid: anything else.

Canonical entities:
{roster_block}

Question: {question}

Return strategy, every mentioned entity's id (entity_ids), and as_of (or null)."""
        try:
            return self.client.structured(
                prompt, tool_name="classify_query",
                tool_description="Classify the query and resolve entity mentions.",
                input_schema=_CLASSIFY_SCHEMA, model=self.client.settings.gen_model,
            )
        except Exception as exc:  # classification must never take the endpoint down
            log.warning("classification failed (%s); defaulting to hybrid", exc)
            return {"strategy": "hybrid", "entity_ids": []}

    @staticmethod
    def _citations(rows: list[dict]) -> list[dict]:
        seen: dict[str, dict] = {}
        for r in rows:
            if r["mid"] not in seen and r.get("quote"):
                seen[r["mid"]] = {"meeting_id": r["mid"], "date": r["mdate"], "quote": r["quote"]}
        return list(seen.values())[:8]

    @staticmethod
    def _subgraph(rows: list[dict]) -> dict:
        nodes: dict[str, dict] = {}
        edges = []
        for r in rows:
            for pid, pname, plabel, pkind in [
                (r["sid"], r["sname"], r["slabel"], r.get("skind")),
                (r["oid"], r["oname"], r["olabel"], r.get("okind")),
            ]:
                node = {"id": pid, "label": pname, "type": plabel}
                if pkind:
                    node["kind"] = pkind
                nodes[pid] = node
            edges.append({
                "source": r["sid"], "target": r["oid"], "type": r["rel"],
                "valid_from": r["vf"], "valid_to": r["vt"],
            })
        return {"nodes": list(nodes.values()), "edges": edges}
