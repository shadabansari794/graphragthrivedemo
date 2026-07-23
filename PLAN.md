# TemporalMind — Backend Build Plan

A dynamic, **bi-temporal** GraphRAG system over LP/GP fundraising meeting transcripts.
Facts are never deleted — new meetings close validity intervals and open new ones.
Every answer cites source meetings with dates. Evaluation-driven (GraphRAG vs. vanilla vector RAG).

## Stack
- **Python 3.11**, FastAPI, LangGraph, Neo4j (bolt driver), Postgres 16 + pgvector.
- **Anthropic Claude** for all LLM calls (extraction, generation, judge). Model: `claude-opus-4-8` for extraction/judge, `claude-haiku-4-5` for cheap/bulk gen where quality allows.
- pydantic v2 models everywhere, type hints throughout, small focused modules, `pytest`.
- Config via `.env`: `ANTHROPIC_API_KEY`, `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD`, `DATABASE_URL`, `LANGFUSE_*`.

## Repo skeleton (built up-front, before Phase 1)
```
backend/
  pyproject.toml            # deps + pytest/ruff config
  .env.example
  common/                   # settings (pydantic-settings), Claude client wrapper, embeddings, logging
  datagen/                  # Phase 1
  graph/                    # Phase 2
  extraction/               # Phase 3
  agent/                    # Phase 4
  alloc/                    # Phase 5
  evals/                    # Phase 6
  api/                      # Phase 7
  tests/                    # pytest per phase
  data/
    universe.json
    transcripts/            # <id>.md + <id>.ground_truth.json
docker-compose.yml          # (repo root) neo4j:5 + postgres:16-pgvector  — already required by CLAUDE.md
.env.example                # (repo root)
README.md                   # (repo root)
```

## Ontology (shared contract — defined in Phase 2, referenced everywhere)
- **Nodes:** Person, Firm(kind=LP|GP), Fund, Strategy, Geography, Meeting.
- **Fact edges:** WORKS_AT, ATTENDED, HAS_APPETITE_FOR, COMMITTED_TO(stage), MANAGES, FOCUSES_ON, INTRODUCED_BY.
- **Every fact edge carries:** `valid_from`, `valid_to` (nullable=still valid), `extracted_from_meeting_id`,
  `extracted_at`, `confidence` (0-1), `source_quote`.

---

## Phase 1 — Synthetic data generator (`backend/datagen/`)
- `universe.py` → deterministic seed **`universe.json`**: ~12 LP firms, ~8 GP firms, ~10 funds (Asia private
  credit, SEA growth equity, secondaries, infra, etc.), ~30 people with roles. Seeded so it's reproducible.
- `scenario.py` → plans the 12-month timeline of ~50 meetings and **injects deliberate temporal evolution**:
  ≥4 LPs with changing appetite, 3 people switching firms, 6 commitments walking considering→soft-circled→
  committed→closed, 3 direct contradictions. Encoded as a structured event script so ground truth is exact.
- `generate.py` → for each planned meeting, Claude writes a 600–1000w transcript (metadata header:
  date + participants) **from** the scripted facts, and we emit a paired **`ground_truth.json`** (typed to the
  ontology) directly from the script — ground truth is authoritative, not re-parsed from prose.
- **Tests:** universe cardinality/refs valid; ground-truth covers all injected evolution; date ordering; word counts.
- *LLM note:* transcript prose needs the API key. I'll make gen resumable and provide a tiny template fallback so
  tests run offline; real runs use Claude.

## Phase 2 — Ontology + temporal graph store (`backend/graph/`)
- `ontology.py` → pydantic v2 node/edge/Fact models + enums (FirmKind, CommitmentStage, RelationType).
- `store.py` → `GraphStore` over Neo4j: `upsert_fact` with **temporal invalidation** (contradicting currently-valid
  edge of same type between resolved entities → set old `valid_to`, open new edge, never delete);
  `point_in_time_query(as_of)`; `fact_history(entity, relation)`. Constraints/indexes on entity ids.
- **Tests:** person changes firm → old WORKS_AT closed + new open, both queryable historically; appetite change;
  point-in-time returns the edge valid at a given date. Uses Neo4j if reachable, else skips with clear marker.

## Phase 3 — Extraction pipeline (`backend/extraction/`)
- `extract.py` → Claude tool-use / JSON-schema structured extraction against the ontology.
- `resolve.py` → entity resolution: embedding similarity over canonical names + alias table
  ("Rob Chen, Meridian" ≡ "Robert Chen at Meridian Capital").
- `contradiction.py` → check candidate facts vs. current graph state.
- `pipeline.py` → route: confidence ≥0.8 & no contradiction → auto-commit via `GraphStore.upsert_fact`;
  else → Postgres `review_queue` (pending/approved/rejected). Chunk transcripts (~300 tok, overlap) → pgvector
  with meeting metadata. Idempotent per meeting id.
- `ingest.py` → CLI `python -m extraction.ingest data/transcripts/` (chronological order).
- **Tests:** resolver merges aliases; router thresholds; idempotency; chunking; contradiction detection (mocked LLM).

## Phase 4 — Agentic retrieval (`backend/agent/`)
- LangGraph: **router** classifies (a) point-in-time factual → Cypher as-of date; (b) temporal evolution →
  `fact_history`; (c) semantic → pgvector + 1-hop graph expansion; (d) hybrid.
- **synthesis** node → answer + **mandatory citations** (meeting id, date, source_quote per claim).
- Returns `{answer, citations[], strategy_used, subgraph{nodes,edges}}`.
- **Tests:** router classification; citation presence; subgraph shape (mocked LLM + seeded store).

## Phase 5 — Allocation intelligence (`backend/alloc/`)
- `recommend_lps(fund_id | fund_spec)` → ranked LPs, score decomposed into **appetite match** (valid
  HAS_APPETITE_FOR vs strategy/geo), **historical pattern** (past commitments to similar strategies),
  **relationship warmth** (recency + frequency of inter-firm meetings). Per-LP explanation strings citing facts.
- **Tests:** scoring components & ordering on a seeded graph; explanations reference real facts.

## Phase 6 — Evaluation (`backend/evals/`)
- Build QA set from `ground_truth.json`: ≥15 **temporal** (recency-dependent; stale-retrieval traps) + ≥15
  standard factual. Implement **vanilla vector-only RAG** baseline. Run both; **LLM judge** for answer
  correctness + **RAGAS faithfulness**. Emit `evals/report.md` comparison table. Langfuse tracing wired through
  extraction + retrieval, **no-op if keys absent**.
- **Tests:** eval-set builder; judge harness on fixtures (mocked); baseline runs.

## Phase 7 — API (`backend/api/`)
- FastAPI: `POST /ingest`, `GET /graph/snapshot?as_of=`, `GET /entity/{id}/history`, `POST /query`,
  `GET /review-queue` + `POST /review-queue/{id}/decision`, `POST /allocate`, `GET /meetings`.
  CORS open for `localhost:3000`. Update root README + a `justfile`/`Makefile` of common commands.
- **Tests:** route schemas via FastAPI `TestClient` (deps mocked).

---

## Conventions & guarantees
- **No hardcoded keys.** Everything through `common/settings.py` (pydantic-settings) reading `.env`.
- **Graceful degradation:** modules requiring Neo4j/Postgres/Anthropic detect absence and skip (tests) or error
  clearly (runtime), so each phase is demonstrable without full infra.
- **Stop after each phase**, show what was built, and run that phase's tests before continuing.

## Open questions (defaults chosen unless you say otherwise)
1. **Embeddings provider.** Anthropic has no embeddings API. Default: local `sentence-transformers`
   (`all-MiniLM-L6-v2`, 384-dim) so there's no extra key. Swap to Voyage/OpenAI if you prefer.
2. **Transcript generation model.** Default `claude-haiku-4-5` for bulk transcript prose (cost), `claude-opus-4-8`
   for extraction + judge. OK?
3. **Scope:** backend only this pass (frontend skeleton dir + docker-compose created, no frontend app code). Correct?
