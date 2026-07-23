"""Postgres-backed human review queue for low-confidence extractions and contradictions.

Each row stores the full serialized Fact so an approval can apply it to the graph verbatim.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

import psycopg

from common.logging import get_logger
from common.settings import Settings, get_settings
from graph.ontology import Fact

log = get_logger("graph.review")

_DDL = """
CREATE TABLE IF NOT EXISTS review_queue (
    id            text PRIMARY KEY,
    subject       text NOT NULL,
    relation      text NOT NULL,
    object        text NOT NULL,
    confidence    double precision NOT NULL,
    quote         text NOT NULL,
    meeting_id    text NOT NULL,
    meeting_date  date NOT NULL,
    contradiction boolean NOT NULL DEFAULT false,
    contradiction_detail text,
    status        text NOT NULL DEFAULT 'pending',
    fact          jsonb NOT NULL
)
"""


class ReviewQueue:
    def __init__(self, settings: Settings | None = None) -> None:
        self._url = (settings or get_settings()).database_url

    def _conn(self) -> psycopg.Connection:
        return psycopg.connect(self._url, autocommit=True)

    def init_schema(self) -> None:
        with self._conn() as c:
            c.execute(_DDL)

    def clear(self) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM review_queue")

    def add(self, fact: Fact, subject_name: str, object_name: str,
            contradiction: bool, detail: str | None) -> str:
        item_id = f"rq-{uuid.uuid4().hex[:10]}"
        with self._conn() as c:
            c.execute(
                "INSERT INTO review_queue (id, subject, relation, object, confidence, quote, "
                "meeting_id, meeting_date, contradiction, contradiction_detail, fact) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (item_id, subject_name, fact.relation.value, object_name, fact.confidence,
                 fact.source_quote, fact.extracted_from_meeting_id,
                 fact.extracted_at.date(), contradiction, detail,
                 json.dumps(fact.model_dump(mode="json"))),
            )
        return item_id

    def items(self) -> list[dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT id, subject, relation, object, confidence, quote, meeting_id, "
                "meeting_date, contradiction, contradiction_detail, status "
                "FROM review_queue ORDER BY contradiction DESC, confidence ASC"
            ).fetchall()
        cols = ["id", "subject", "relation", "object", "confidence", "quote", "meeting_id",
                "meeting_date", "contradiction", "contradiction_detail", "status"]
        out = []
        for row in rows:
            d = dict(zip(cols, row))
            d["meeting_date"] = d["meeting_date"].isoformat()
            out.append(d)
        return out

    def decide(self, item_id: str, approved: bool) -> Fact | None:
        """Mark the row; return the stored Fact when approved (caller applies it to the graph)."""
        status = "approved" if approved else "rejected"
        with self._conn() as c:
            row = c.execute(
                "UPDATE review_queue SET status = %s WHERE id = %s RETURNING fact",
                (status, item_id),
            ).fetchone()
        if row is None:
            return None
        return Fact.model_validate(row[0]) if approved else None
