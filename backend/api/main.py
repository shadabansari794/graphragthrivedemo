"""FastAPI backend serving the frontend contract over the temporal knowledge graph.

Endpoints (see frontend/lib/api.ts): POST /query, GET /graph/snapshot, GET /entity/{id}/history,
GET /review-queue, POST /review-queue/{id}/decision, POST /allocate, GET /meetings, GET /health.

CORS is permissive: the browser calls cross-origin from :3000 and treats CORS failures as
"backend unreachable" (silent mock mode).
"""
from __future__ import annotations

import json
from datetime import date
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agent.graphrag import GraphRAG
from alloc.scorer import AllocationScorer
from common.llm import LLMClient
from common.logging import get_logger
from common.settings import TRANSCRIPTS_DIR, get_settings
from graph.review import ReviewQueue
from graph.store import GraphStore

log = get_logger("api")

app = FastAPI(title="TemporalMind API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# Lazily-built singletons so startup is instant and the first probe answers within 1.2s.
@lru_cache
def _store() -> GraphStore:
    return GraphStore()


@lru_cache
def _queue() -> ReviewQueue:
    q = ReviewQueue()
    q.init_schema()
    return q


@lru_cache
def _rag() -> GraphRAG:
    return GraphRAG(_store(), LLMClient())


@lru_cache
def _scorer() -> AllocationScorer:
    return AllocationScorer(_store())


# ------------------------------------------------------------------ request models


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)


class DecisionRequest(BaseModel):
    approved: bool


class AllocateRequest(BaseModel):
    strategy: str
    geography: str
    fund_size: float = Field(gt=0)


# ------------------------------------------------------------------ endpoints


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/query")
def query(req: QueryRequest) -> dict:
    return _rag().answer(req.question)


@app.get("/graph/snapshot")
def graph_snapshot(as_of: str) -> dict:
    try:
        as_of_date = date.fromisoformat(as_of)
    except ValueError:
        raise HTTPException(status_code=422, detail=f"as_of must be YYYY-MM-DD, got {as_of!r}")
    return _store().snapshot(as_of_date)


@app.get("/entity/{entity_id}/history")
def entity_history(entity_id: str) -> dict:
    result = _store().entity_history(entity_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"unknown entity {entity_id!r}")
    return result


@app.get("/review-queue")
def review_queue() -> dict:
    return {"items": _queue().items()}


@app.post("/review-queue/{item_id}/decision")
def review_decision(item_id: str, req: DecisionRequest) -> dict:
    fact = _queue().decide(item_id, req.approved)
    if req.approved and fact is not None:
        action, _ = _store().apply_fact(fact)
        log.info("review %s approved -> graph action %s", item_id, action.value)
    return {"id": item_id, "status": "approved" if req.approved else "rejected"}


@app.post("/allocate")
def allocate(req: AllocateRequest) -> dict:
    return {
        "recommendations": _scorer().recommend(req.strategy, req.geography, req.fund_size)
    }


@app.get("/meetings")
def meetings() -> dict:
    out = []
    for path in sorted(TRANSCRIPTS_DIR.glob("m*.ground_truth.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        out.append({
            "id": meta["meeting_id"],
            "date": meta["date"],
            "title": meta["title"],
            "participants": meta.get("participant_ids", []),
        })
    return {"meetings": out}
