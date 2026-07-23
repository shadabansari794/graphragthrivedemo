"""Neo4j graph store: universe nodes + bi-temporal fact edges, and the read queries the API needs.

Edges are typed by relation and carry ``valid_from``/``valid_to`` (world time) plus provenance
(``meeting_id``, ``meeting_date``, ``confidence``, ``quote``). A slot's history is the set of
edges sharing its key, at most one of which is open (``valid_to IS NULL``).
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from neo4j import GraphDatabase

from common.logging import get_logger
from common.settings import Settings, get_settings
from graph.ontology import Fact, RelationType
from graph.temporal import Action, OpenFact, decide

log = get_logger("graph.store")

_NODE_KEYS = [("Person", "people"), ("Firm", "firms"), ("Fund", "funds"),
              ("Strategy", "strategies"), ("Geography", "geographies")]

# WORKS_AT is single-valued: the slot ignores the object (a new employer supersedes the old).
_SINGLE_VALUED = {RelationType.WORKS_AT}


class GraphStore:
    def __init__(self, settings: Settings | None = None) -> None:
        s = settings or get_settings()
        self._driver = GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))

    def close(self) -> None:
        self._driver.close()

    # ------------------------------------------------------------------ setup

    def init_schema(self) -> None:
        with self._driver.session() as s:
            for label in ["Person", "Firm", "Fund", "Strategy", "Geography", "Meeting"]:
                s.run(
                    f"CREATE CONSTRAINT {label.lower()}_id IF NOT EXISTS "
                    f"FOR (n:{label}) REQUIRE n.id IS UNIQUE"
                )

    def load_universe(self, universe_path: Path) -> None:
        u = json.loads(universe_path.read_text(encoding="utf-8"))
        with self._driver.session() as s:
            for label, key in _NODE_KEYS:
                for ent in u.get(key, []):
                    props = {"id": ent["id"], "name": ent.get("name", ent["id"])}
                    if label == "Firm":
                        props["kind"] = ent["kind"]
                    s.run(
                        f"MERGE (n:{label} {{id: $id}}) SET n += $props",
                        id=ent["id"], props=props,
                    )
        log.info("universe loaded into Neo4j")

    def upsert_meeting(self, meeting_id: str, meeting_date: date, title: str) -> None:
        with self._driver.session() as s:
            s.run(
                "MERGE (m:Meeting {id: $id}) SET m.date = $date, m.title = $title",
                id=meeting_id, date=meeting_date.isoformat(), title=title,
            )

    # ------------------------------------------------------------------ writes

    def _open_fact(self, fact: Fact) -> OpenFact | None:
        """Fetch the currently-open edge in this fact's slot, if any."""
        obj_filter = "" if fact.relation in _SINGLE_VALUED else "AND b.id = $obj"
        q = (
            f"MATCH (a {{id: $subj}})-[r:{fact.relation.value}]->(b) "
            f"WHERE r.valid_to IS NULL {obj_filter} "
            "RETURN b.id AS object_id, r.stage AS stage, r.appetite AS appetite LIMIT 1"
        )
        with self._driver.session() as s:
            rec = s.run(q, subj=fact.subject_id, obj=fact.object_id).single()
        return OpenFact(rec["object_id"], rec["stage"], rec["appetite"]) if rec else None

    def apply_fact(self, fact: Fact) -> tuple[Action, str | None]:
        """Bi-temporally apply one fact. Returns the action taken (review actions do NOT write)."""
        action, detail = decide(fact, self._open_fact(fact))
        if action in (Action.SKIP_DUPLICATE, Action.REVIEW_LOW_CONFIDENCE,
                      Action.REVIEW_CONTRADICTION):
            return action, detail

        with self._driver.session() as s:
            if action is Action.SUPERSEDE:
                obj_filter = "" if fact.relation in _SINGLE_VALUED else "AND b.id = $obj"
                s.run(
                    f"MATCH (a {{id: $subj}})-[r:{fact.relation.value}]->(b) "
                    f"WHERE r.valid_to IS NULL {obj_filter} SET r.valid_to = $closed",
                    subj=fact.subject_id, obj=fact.object_id,
                    closed=fact.valid_from.isoformat(),
                )
            s.run(
                f"MATCH (a {{id: $subj}}), (b {{id: $obj}}) "
                f"CREATE (a)-[r:{fact.relation.value} {{"
                "valid_from: $vf, meeting_id: $mid, meeting_date: $mdate, "
                "confidence: $conf, quote: $quote, stage: $stage, appetite: $appetite}]->(b)",
                subj=fact.subject_id, obj=fact.object_id,
                vf=fact.valid_from.isoformat(),
                mid=fact.extracted_from_meeting_id,
                mdate=fact.extracted_at.date().isoformat(),
                conf=fact.confidence, quote=fact.source_quote,
                stage=fact.stage.value if fact.stage else None,
                appetite=fact.appetite.value if fact.appetite else None,
            )
        return action, detail

    def wipe_facts(self) -> None:
        """Remove all relationships (nodes stay); used for idempotent re-loads."""
        with self._driver.session() as s:
            s.run("MATCH ()-[r]->() DELETE r")

    # ------------------------------------------------------------------ reads

    def snapshot(self, as_of: date, superseded_window_days: int = 75) -> dict[str, Any]:
        """Facts valid as of a date, plus recently-superseded ones (rendered dashed by the UI)."""
        q = (
            "MATCH (a)-[r]->(b) WHERE r.valid_from <= $as_of AND "
            "(r.valid_to IS NULL OR r.valid_to > $recent) "
            "RETURN a.id AS sid, labels(a)[0] AS slabel, a.name AS sname, a.kind AS skind, "
            "b.id AS oid, labels(b)[0] AS olabel, b.name AS oname, b.kind AS okind, "
            "type(r) AS rel, r.valid_from AS vf, r.valid_to AS vt"
        )
        recent = date.fromordinal(as_of.toordinal() - superseded_window_days).isoformat()
        nodes: dict[str, dict] = {}
        edges: list[dict] = []
        with self._driver.session() as s:
            for rec in s.run(q, as_of=as_of.isoformat(), recent=recent):
                # an edge closed before as_of is "recently superseded"; still valid if vt is null/future
                vt = rec["vt"]
                for pid, plabel, pname, pkind in [
                    (rec["sid"], rec["slabel"], rec["sname"], rec["skind"]),
                    (rec["oid"], rec["olabel"], rec["oname"], rec["okind"]),
                ]:
                    node = {"id": pid, "label": pname, "type": plabel}
                    if pkind:
                        node["kind"] = pkind
                    nodes[pid] = node
                edges.append({
                    "source": rec["sid"], "target": rec["oid"], "type": rec["rel"],
                    "valid_from": rec["vf"],
                    "valid_to": vt if (vt and vt <= as_of.isoformat()) else None,
                })
        return {"nodes": list(nodes.values()), "edges": edges, "as_of": as_of.isoformat()}

    def entity_history(self, entity_id: str) -> dict[str, Any] | None:
        """The entity plus every fact (in or out, open or closed) touching it, newest first."""
        with self._driver.session() as s:
            ent = s.run(
                "MATCH (n {id: $id}) RETURN n.id AS id, n.name AS name, "
                "labels(n)[0] AS type, n.kind AS kind", id=entity_id,
            ).single()
            if ent is None:
                return None
            rows = s.run(
                "MATCH (n {id: $id})-[r]-(other) WHERE NOT other:Meeting "
                "RETURN type(r) AS rel, startNode(r).id AS src, other.id AS oid, "
                "other.name AS oname, r.valid_from AS vf, r.valid_to AS vt, "
                "r.meeting_id AS mid, r.meeting_date AS mdate, r.confidence AS conf, "
                "r.quote AS quote, r.stage AS stage, r.appetite AS appetite "
                "ORDER BY r.valid_from DESC",
                id=entity_id,
            ).data()
        entity = {"id": ent["id"], "label": ent["name"], "type": ent["type"]}
        if ent["kind"]:
            entity["kind"] = ent["kind"]
        facts = [
            {
                "relation": r["rel"] if r["src"] == entity_id else f"{r['rel']} (incoming)",
                "target": r["oname"], "target_id": r["oid"],
                "valid_from": r["vf"], "valid_to": r["vt"],
                "meeting_id": r["mid"], "meeting_date": r["mdate"],
                "confidence": r["conf"], "quote": r["quote"],
                "stage": r["stage"], "appetite": r["appetite"],
            }
            for r in rows
        ]
        return {"entity": entity, "facts": facts}

    def facts_for_entities(self, entity_ids: list[str], as_of: date | None = None) -> list[dict]:
        """All fact rows touching any of the entities (used by /query retrieval)."""
        clause = "" if as_of is None else (
            "AND r.valid_from <= $as_of AND (r.valid_to IS NULL OR r.valid_to > $as_of) "
        )
        q = (
            "MATCH (a)-[r]->(b) WHERE (a.id IN $ids OR b.id IN $ids) " + clause +
            "RETURN a.id AS sid, a.name AS sname, labels(a)[0] AS slabel, a.kind AS skind, "
            "b.id AS oid, b.name AS oname, labels(b)[0] AS olabel, b.kind AS okind, "
            "type(r) AS rel, r.valid_from AS vf, r.valid_to AS vt, r.meeting_id AS mid, "
            "r.meeting_date AS mdate, r.confidence AS conf, r.quote AS quote, "
            "r.stage AS stage, r.appetite AS appetite ORDER BY r.valid_from"
        )
        with self._driver.session() as s:
            return s.run(q, ids=entity_ids,
                         as_of=as_of.isoformat() if as_of else None).data()

    def facts_all(self, limit: int = 80) -> list[dict]:
        """A bounded sample of every fact row (fallback retrieval for un-anchored questions)."""
        q = (
            "MATCH (a)-[r]->(b) "
            "RETURN a.id AS sid, a.name AS sname, labels(a)[0] AS slabel, a.kind AS skind, "
            "b.id AS oid, b.name AS oname, labels(b)[0] AS olabel, b.kind AS okind, "
            "type(r) AS rel, r.valid_from AS vf, r.valid_to AS vt, r.meeting_id AS mid, "
            "r.meeting_date AS mdate, r.confidence AS conf, r.quote AS quote, "
            "r.stage AS stage, r.appetite AS appetite ORDER BY r.valid_from LIMIT $limit"
        )
        with self._driver.session() as s:
            return s.run(q, limit=limit).data()

    def lp_firms(self) -> list[dict]:
        with self._driver.session() as s:
            return s.run(
                "MATCH (f:Firm {kind: 'LP'}) RETURN f.id AS id, f.name AS name ORDER BY f.name"
            ).data()
