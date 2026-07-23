# TemporalMind

A portfolio-grade demo of a **temporal (bi-temporal) knowledge graph** built incrementally from LP/GP
fundraising meeting transcripts in private markets, with **agentic GraphRAG** retrieval and an **LP↔fund
allocation** recommendation feature. Every extracted fact carries validity intervals (world time) plus
provenance (source meeting + date); new meetings never delete facts — they close old validity intervals and
open new ones. Low-confidence or contradictory extractions go to a human review queue, and every answer cites
the source meetings it relied on. The system is evaluation-driven: a vanilla vector-RAG baseline is compared
against GraphRAG on a temporal QA set.

## Architecture (placeholder)

```
transcripts ──▶ extraction (Claude tool-use) ──▶ entity resolution ──▶ contradiction check
                                                                            │
                              confidence ≥ 0.8 & no conflict ───────────────┼──▶ GraphStore.upsert_fact
                                                                            │       (bi-temporal invalidation)
                              else ───────────────────────────────────────▶└──▶ review_queue (Postgres)

           transcript chunks ──▶ embeddings ──▶ pgvector

query ──▶ LangGraph agent (router: point-in-time | evolution | semantic | hybrid)
              ├─ Cypher as-of date        (Neo4j temporal graph)
              ├─ fact_history traversal
              └─ pgvector + 1-hop expand
          ──▶ synthesis (answer + citations + evidence subgraph)

fund spec ──▶ allocation (appetite match · historical pattern · relationship warmth) ──▶ ranked LPs
```

- **backend/** — Python 3.11, FastAPI, LangGraph, Neo4j, pgvector, RAGAS, Langfuse.
- **frontend/** — Next.js 14 App Router, TypeScript, Tailwind, react-force-graph *(not built in this pass)*.

## Quickstart

```bash
# 1. Infra
docker compose up -d                 # neo4j:5 + postgres:16 (pgvector)

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env                 # fill in ANTHROPIC_API_KEY
python -m datagen                    # generate universe + 50 transcripts + ground truth
pytest                               # run tests
uvicorn api.main:app --reload        # serve API on :8000 (Phase 7)

# 3. Frontend
cd ../frontend
npm install
cp .env.local.example .env.local     # NEXT_PUBLIC_API_BASE=http://localhost:8000
npm run dev                          # http://localhost:3000
```

## Frontend

Next.js 14 (App Router) · TypeScript · Tailwind · `react-force-graph-2d`. Four pages behind a shared
sidebar:

- **/chat** — ask the graph; cited answers with a strategy badge and an evidence subgraph.
- **/graph** — full-graph explorer with a month **time-slider** that refetches the as-of snapshot
  (watch facts open and close); click a node for its fact-history timeline.
- **/review** — human-in-the-loop queue for low-confidence / contradictory extractions.
- **/allocate** — rank LPs for a fund with a decomposed score (appetite · history · warmth).

The typed API client lives in [frontend/lib/api.ts](frontend/lib/api.ts). **It degrades gracefully:**
when the backend is unreachable it serves realistic **mock data** drawn from the synthetic universe
(a banner makes this explicit), so the UI is fully previewable before the backend is up. Set
`NEXT_PUBLIC_FORCE_MOCK=1` to always use mock data.

```bash
npm run dev         # dev server (do not run `npm run build` while dev is running — they share .next)
npm run build       # production build
npm run start       # serve the production build
npm run typecheck   # tsc --noEmit
npm run lint        # next lint
```

> **Note (this machine):** the `C:` drive is full, so npm's cache is redirected to `D:` via
> `frontend/.npmrc`. `pip` needs the same (`TMPDIR`/`PIP_CACHE_DIR` → `D:`).

See [PLAN.md](PLAN.md) (backend) and [frontend/PLAN.md](frontend/PLAN.md) for the phased build plans.
