# TemporalMind — Frontend Build Plan

Next.js 14 (App Router) · TypeScript · Tailwind. A dense, professional console for a private-markets
audience — Linear/Attio restraint, dark-friendly neutral palette, Inter. No AI-cliché gradients.

## Backend contract (typed in `lib/api.ts`)
Base URL `http://localhost:8000` (via `NEXT_PUBLIC_API_BASE`, default that).

| Method | Path | Body / Query | Returns |
|---|---|---|---|
| POST | `/query` | `{question}` | `{answer, citations[{meeting_id,date,quote}], strategy_used, subgraph{nodes[{id,label,type}], edges[{source,target,type,valid_from,valid_to}]}}` |
| GET | `/graph/snapshot` | `?as_of=YYYY-MM-DD` | `{nodes[], edges[]}` (same node/edge shape) |
| GET | `/entity/{id}/history` | — | `{entity, facts[{relation,target,valid_from,valid_to,meeting_id,meeting_date,confidence,quote}]}` |
| GET | `/review-queue` | — | `{items[{id,subject,relation,object,confidence,quote,meeting_id,meeting_date,contradiction}]}` |
| POST | `/review-queue/{id}/decision` | `{approved}` | `{id,status}` |
| POST | `/allocate` | `{strategy,geography,fund_size}` | `{recommendations[{lp_id,lp_name,total_score,breakdown{appetite_match,historical_pattern,relationship_warmth},explanations[{text,citations[]}]}]}` |
| GET | `/meetings` | — | `{meetings[{id,date,title,participants[]}]}` |

Client is resilient: every call has typed request/response, a timeout, and throws a typed `ApiError`
so pages can render graceful "backend unreachable" states. All types live in `lib/types.ts`.

## Design system
- **Palette:** neutral zinc scale for surfaces/text; single restrained accent (slate-blue `#5b8def`-ish,
  tuned) for interactive + primary nodes. Semantic: emerald (valid/approve), amber (contradiction),
  rose (reject/superseded). Dark-first, works in light.
- **Type:** Inter via `next/font`. Tight tracking on headings, generous line-height on body.
- **Node-type colours** (shared token map, used by both force graphs + legends): Person, Firm(LP),
  Firm(GP), Fund, Strategy, Geography, Meeting.
- **Superseded facts** (edge `valid_to` set) render **dashed + muted** everywhere.

## Structure
```
frontend/
  app/
    layout.tsx           # sidebar shell + fonts + globals
    page.tsx             # → redirect to /chat
    chat/page.tsx  graph/page.tsx  review/page.tsx  allocate/page.tsx
  components/
    layout/Sidebar.tsx, TopBar.tsx, PageHeader.tsx
    common/ Skeleton, ErrorState, EmptyState, Badge, Chip, ConfidenceBar, ScoreBar
    graph/ ForceGraph.tsx (dynamic, ssr:false), GraphLegend.tsx, TimeSlider.tsx
    chat/ ChatPanel, MessageBubble, CitationChip, EvidencePanel, StrategyBadge, ExampleQuestions
    review/ ReviewTable, ReviewRow, ContradictionTag
    allocate/ AllocateForm, LpCard, ScoreDecomposition
    entity/ EntityDrawer, FactTimeline
  lib/ api.ts, types.ts, format.ts, colors.ts, useApi.ts (fetch hook w/ loading+error)
```

## Build order (checkpoint after the shell)
0. **Scaffold + config** — package.json, tsconfig, tailwind, next config, `.npmrc` (cache→D:).
1. **API client + types + layout shell** — `lib/api.ts`, `lib/types.ts`, `lib/colors.ts`, sidebar
   layout, design tokens, placeholder pages. **← show here, then continue.**
2. `/chat` — chat + evidence panel, citation chips, strategy badge, subgraph force-graph, 4 example Qs.
3. `/graph` — full snapshot force-graph + **month time-slider** (the money shot) + entity drawer w/ timeline.
4. `/review` — pending table, confidence bars, contradiction warnings, optimistic approve/reject, empty state.
5. `/allocate` — form → ranked LP cards with stacked score decomposition + cited explanations.

## Conventions
- Small components, server components where possible; `"use client"` only where interactivity needs it.
- Loading skeletons + error/empty states on every data surface. No `localStorage`.
- `react-force-graph-2d` dynamically imported (`ssr:false`) — it touches `window`.
- npm scripts: `dev`, `build`, `start`, `lint`, `typecheck`. Root README gets a frontend section.
```
