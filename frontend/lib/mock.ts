/**
 * Mock backend — realistic data drawn from the Phase-1 synthetic universe so every page is fully
 * previewable before the FastAPI backend exists. `lib/api.ts` falls back to these when the real
 * backend is unreachable (and a banner tells the user). All temporal behaviour (appetite changes,
 * commitment progression, superseded facts) is encoded here so the /graph time-slider is live.
 */
import type {
  AllocateRequest,
  AllocateResponse,
  EntityHistory,
  FirmKind,
  GraphEdge,
  GraphNode,
  GraphSnapshot,
  HistoryFact,
  LpRecommendation,
  MeetingsResponse,
  NodeType,
  QueryResponse,
  ReviewItem,
  ReviewQueue,
  Subgraph,
} from "./types";

// --------------------------------------------------------------------------- entities

interface Ent {
  id: string;
  label: string;
  type: NodeType;
  kind?: FirmKind;
}

const E = (id: string, label: string, type: NodeType, kind?: FirmKind): [string, Ent] => [
  id,
  { id, label, type, kind },
];

export const ENTITIES: Record<string, Ent> = Object.fromEntries([
  // LP firms
  E("firm-meridian", "Meridian Capital Partners", "Firm", "LP"),
  E("firm-tancred", "Tancred Sovereign Wealth", "Firm", "LP"),
  E("firm-cedargrove", "Cedar Grove Endowment", "Firm", "LP"),
  E("firm-lumen", "Lumen Insurance Group", "Firm", "LP"),
  E("firm-goldreef", "Gold Reef Investment Authority", "Firm", "LP"),
  E("firm-harborline", "Harborline Pension Trust", "Firm", "LP"),
  E("firm-kestrel", "Kestrel Fund-of-Funds", "Firm", "LP"),
  E("firm-northwind", "Northwind Capital Advisors", "Firm", "LP"),
  // GP firms
  E("firm-arclight", "Arclight Asia", "Firm", "GP"),
  E("firm-terrafirma", "Terra Firma Infrastructure", "Firm", "GP"),
  E("firm-stormpetrel", "Storm Petrel Secondaries", "Firm", "GP"),
  E("firm-summit-peak", "Summit Peak Capital", "Firm", "GP"),
  E("firm-banyan", "Banyan Growth Capital", "Firm", "GP"),
  E("firm-indus-vale", "Indus Vale Ventures", "Firm", "GP"),
  E("firm-brightstraits", "Bright Straits Capital", "Firm", "GP"),
  // funds
  E("fund-arclight-credit-iii", "Arclight Asia Credit Fund III", "Fund"),
  E("fund-terrafirma-infra-ii", "Terra Firma Asia Infra Debt II", "Fund"),
  E("fund-stormpetrel-sec-iv", "Storm Petrel Secondaries IV", "Fund"),
  E("fund-summit-growth-ii", "Summit Peak SEA Growth II", "Fund"),
  E("fund-banyan-growth-iii", "Banyan SEA Growth Fund III", "Fund"),
  E("fund-indus-venture-ii", "Indus Vale India Venture II", "Fund"),
  // strategies
  E("strat-asia-private-credit", "Asia private credit", "Strategy"),
  E("strat-infra-debt", "Infrastructure debt", "Strategy"),
  E("strat-secondaries", "Secondaries", "Strategy"),
  E("strat-sea-growth-equity", "SEA growth equity", "Strategy"),
  E("strat-india-venture", "India venture", "Strategy"),
  E("strat-china-buyout", "China buyout", "Strategy"),
  E("strat-climate-infra", "Climate infrastructure", "Strategy"),
  // geographies
  E("geo-apac", "APAC", "Geography"),
  E("geo-sea", "Southeast Asia", "Geography"),
  E("geo-global", "Global", "Geography"),
  E("geo-india", "India", "Geography"),
  E("geo-china", "China", "Geography"),
  // people
  E("p-rob-chen", "Robert Chen", "Person"),
  E("p-anita-rao", "Anita Rao", "Person"),
  E("p-helen-zhou", "Helen Zhou", "Person"),
  E("p-marcus-tan", "Marcus Tan", "Person"),
  E("p-mei-lin", "Mei Lin Tan", "Person"),
  E("p-priya-nair", "Priya Nair", "Person"),
  E("p-siti-rahman", "Siti Rahman", "Person"),
  E("p-farah-aziz", "Farah Aziz", "Person"),
]);

// --------------------------------------------------------------------------- facts (temporal)

interface MFact {
  subject: string;
  relation: string;
  object: string;
  valid_from: string;
  valid_to: string | null;
  meeting_id: string;
  meeting_date: string;
  confidence: number;
  quote: string;
  stage?: string;
  appetite?: string;
}

const START = "2025-01-01";

// Structural (stable) facts: employment, management, focus.
const STRUCTURAL: MFact[] = [
  works("p-rob-chen", "firm-meridian", START, null, "m001", "2025-01-09"),
  works("p-anita-rao", "firm-meridian", START, null, "m001", "2025-01-09"),
  works("p-helen-zhou", "firm-arclight", START, null, "m003", "2025-01-14"),
  // Marcus Tan switches firms mid-year → prior edge closes
  works("p-marcus-tan", "firm-arclight", START, "2025-08-26", "m001", "2025-01-09"),
  works("p-marcus-tan", "firm-brightstraits", "2025-08-26", null, "m041", "2025-08-26"),
  works("p-mei-lin", "firm-tancred", START, null, "m004", "2025-01-28"),
  works("p-priya-nair", "firm-cedargrove", START, null, "m002", "2025-01-21"),
  works("p-siti-rahman", "firm-lumen", START, null, "m007", "2025-02-11"),
  works("p-farah-aziz", "firm-goldreef", START, null, "m019", "2025-03-11"),
  manages("firm-arclight", "fund-arclight-credit-iii"),
  manages("firm-terrafirma", "fund-terrafirma-infra-ii"),
  manages("firm-stormpetrel", "fund-stormpetrel-sec-iv"),
  manages("firm-summit-peak", "fund-summit-growth-ii"),
  manages("firm-banyan", "fund-banyan-growth-iii"),
  manages("firm-indus-vale", "fund-indus-venture-ii"),
  focus("fund-arclight-credit-iii", "strat-asia-private-credit"),
  focus("fund-arclight-credit-iii", "geo-apac"),
  focus("fund-terrafirma-infra-ii", "strat-infra-debt"),
  focus("fund-terrafirma-infra-ii", "geo-apac"),
  focus("fund-stormpetrel-sec-iv", "strat-secondaries"),
  focus("fund-stormpetrel-sec-iv", "geo-global"),
  focus("fund-summit-growth-ii", "strat-sea-growth-equity"),
  focus("fund-summit-growth-ii", "geo-sea"),
  focus("fund-banyan-growth-iii", "strat-sea-growth-equity"),
  focus("fund-banyan-growth-iii", "geo-sea"),
  focus("fund-indus-venture-ii", "strat-india-venture"),
  focus("fund-indus-venture-ii", "geo-india"),
];

// Evolving facts: appetite changes + commitment progression.
const EVOLVING: MFact[] = [
  // Meridian appetite for Asia private credit: HIGH → LOW
  appetite("firm-meridian", "strat-asia-private-credit", "high", "2025-01-14", "2025-08-12",
    "m003", "2025-01-14", "Meridian has strong conviction in Asia private credit and is targeting new allocations"),
  appetite("firm-meridian", "strat-asia-private-credit", "low", "2025-08-12", null,
    "m039", "2025-08-12", "Our Asia credit book is now full post-Arclight; we're pulling back on new commitments"),
  // Cedar Grove secondaries: LOW → HIGH
  appetite("firm-cedargrove", "strat-secondaries", "low", "2025-01-21", "2025-05-27",
    "m002", "2025-01-21", "Secondaries aren't a near-term priority for us"),
  appetite("firm-cedargrove", "strat-secondaries", "high", "2025-05-27", null,
    "m026", "2025-05-27", "We're pivoting hard into secondaries for portfolio liquidity"),
  // Lumen SEA growth: HIGH → NONE
  appetite("firm-lumen", "strat-sea-growth-equity", "high", "2025-02-11", "2025-07-08",
    "m007", "2025-02-11", "SEA growth is our top thematic overweight for the year"),
  appetite("firm-lumen", "strat-sea-growth-equity", "none", "2025-07-08", null,
    "m033", "2025-07-08", "We're pausing all SEA growth deployment this cycle"),
  // Tancred China buyout: HIGH → LOW ; and a pivot into infra debt
  appetite("firm-tancred", "strat-china-buyout", "high", "2025-01-28", "2025-06-17",
    "m004", "2025-01-28", "We're over-weighting China control deals for this vintage"),
  appetite("firm-tancred", "strat-china-buyout", "low", "2025-06-17", null,
    "m029", "2025-06-17", "We're cooling on China buyout amid policy uncertainty"),
  appetite("firm-tancred", "strat-infra-debt", "high", "2025-04-22", null,
    "m022", "2025-04-22", "We're rotating the freed-up China budget into Asia infra debt"),
  // Gold Reef climate infra: MODERATE → HIGH
  appetite("firm-goldreef", "strat-climate-infra", "moderate", "2025-03-11", "2025-09-16",
    "m019", "2025-03-11", "We're exploring climate infrastructure selectively"),
  appetite("firm-goldreef", "strat-climate-infra", "high", "2025-09-16", null,
    "m043", "2025-09-16", "Climate infra is now a board-level mandate for us"),
  // Meridian → Arclight Credit III commitment progression (4 stages as segments)
  ...commitmentProgression(
    "firm-meridian", "fund-arclight-credit-iii",
    [
      ["considering", "2025-02-04", "m005", "Meridian is actively considering Arclight Asia Credit Fund III"],
      ["soft-circled", "2025-04-15", "m020", "Meridian has soft-circled Arclight Asia Credit Fund III"],
      ["committed", "2025-06-10", "m028", "Meridian has committed to Arclight Asia Credit Fund III"],
      ["closed", "2025-09-09", "m042", "Meridian has closed its commitment to Arclight Asia Credit Fund III"],
    ],
  ),
  // Cedar Grove → Storm Petrel Secondaries IV progression
  ...commitmentProgression(
    "firm-cedargrove", "fund-stormpetrel-sec-iv",
    [
      ["considering", "2025-01-21", "m002", "Cedar Grove is actively considering Storm Petrel Secondaries IV"],
      ["soft-circled", "2025-04-08", "m018", "Cedar Grove has soft-circled Storm Petrel Secondaries IV"],
      ["committed", "2025-06-24", "m031", "Cedar Grove has committed to Storm Petrel Secondaries IV"],
      ["closed", "2025-09-23", "m044", "Cedar Grove has closed its commitment to Storm Petrel Secondaries IV"],
    ],
  ),
  // Tancred → Terra Firma Infra Debt II progression
  ...commitmentProgression(
    "firm-tancred", "fund-terrafirma-infra-ii",
    [
      ["considering", "2025-02-18", "m009", "Tancred is actively considering Terra Firma Asia Infra Debt II"],
      ["soft-circled", "2025-05-06", "m024", "Tancred has soft-circled Terra Firma Asia Infra Debt II"],
      ["committed", "2025-07-15", "m035", "Tancred has committed to Terra Firma Asia Infra Debt II"],
      ["closed", "2025-10-14", "m047", "Tancred has closed its commitment to Terra Firma Asia Infra Debt II"],
    ],
  ),
];

export const FACTS: MFact[] = [...STRUCTURAL, ...EVOLVING];

// --- fact builders ---

function works(s: string, o: string, vf: string, vt: string | null, mid: string, md: string): MFact {
  return {
    subject: s, relation: "WORKS_AT", object: o, valid_from: vf, valid_to: vt,
    meeting_id: mid, meeting_date: md, confidence: 0.97,
    quote: `${ENTITIES[s]?.label} works at ${ENTITIES[o]?.label}`,
  };
}
function manages(s: string, o: string): MFact {
  return {
    subject: s, relation: "MANAGES", object: o, valid_from: START, valid_to: null,
    meeting_id: "m001", meeting_date: "2025-01-09", confidence: 0.99,
    quote: `${ENTITIES[o]?.label} is managed by ${ENTITIES[s]?.label}`,
  };
}
function focus(s: string, o: string): MFact {
  return {
    subject: s, relation: "FOCUSES_ON", object: o, valid_from: START, valid_to: null,
    meeting_id: "m001", meeting_date: "2025-01-09", confidence: 0.98,
    quote: `${ENTITIES[s]?.label} focuses on ${ENTITIES[o]?.label}`,
  };
}
function appetite(
  s: string, o: string, level: string, vf: string, vt: string | null,
  mid: string, md: string, quote: string,
): MFact {
  return {
    subject: s, relation: "HAS_APPETITE_FOR", object: o, valid_from: vf, valid_to: vt,
    meeting_id: mid, meeting_date: md, confidence: 0.9, quote, appetite: level,
  };
}
function commitmentProgression(
  lp: string, fund: string, steps: [string, string, string, string][],
): MFact[] {
  return steps.map(([stage, from, mid, quote], i) => {
    const next = steps[i + 1];
    return {
      subject: lp, relation: "COMMITTED_TO", object: fund,
      valid_from: from, valid_to: next ? next[1] : null,
      meeting_id: mid, meeting_date: from, confidence: 0.92, quote, stage,
    } satisfies MFact;
  });
}

// --------------------------------------------------------------------------- snapshot

function isValidAt(f: MFact, asOf: string): boolean {
  return f.valid_from <= asOf && (f.valid_to === null || f.valid_to > asOf);
}

function nodeOf(id: string): GraphNode {
  const e = ENTITIES[id];
  return e ? { id: e.id, label: e.label, type: e.type, kind: e.kind } : { id, label: id, type: "Firm" };
}

function edgeOf(f: MFact): GraphEdge {
  return {
    source: f.subject, target: f.object, type: f.relation,
    valid_from: f.valid_from, valid_to: f.valid_to,
  };
}

/** Snapshot as of a date: currently-valid facts, plus (for context) recently-superseded appetite &
 * commitment edges shown dashed so the graph reads as a *history*, not just a point state. */
export function mockSnapshot(asOf: string): GraphSnapshot {
  const valid = FACTS.filter((f) => isValidAt(f, asOf));
  // include superseded appetite/commitment edges whose validity ended within the prior 60 days
  const recentlyClosed = FACTS.filter(
    (f) =>
      f.valid_to !== null &&
      f.valid_to <= asOf &&
      daysBetween(f.valid_to, asOf) <= 75 &&
      (f.relation === "HAS_APPETITE_FOR" || f.relation === "COMMITTED_TO"),
  );
  const chosen = [...valid, ...recentlyClosed];
  const nodeIds = new Set<string>();
  chosen.forEach((f) => {
    nodeIds.add(f.subject);
    nodeIds.add(f.object);
  });
  return {
    as_of: asOf,
    nodes: [...nodeIds].map(nodeOf),
    edges: chosen.map(edgeOf),
  };
}

function daysBetween(a: string, b: string): number {
  return Math.abs((Date.parse(b) - Date.parse(a)) / 86_400_000);
}

// --------------------------------------------------------------------------- entity history

export function mockHistory(id: string): EntityHistory {
  const facts: HistoryFact[] = FACTS.filter((f) => f.subject === id || f.object === id)
    .map((f) => {
      const asObject = f.object === id;
      return {
        relation: f.relation,
        target: asObject ? ENTITIES[f.subject]?.label ?? f.subject : ENTITIES[f.object]?.label ?? f.object,
        target_id: asObject ? f.subject : f.object,
        valid_from: f.valid_from,
        valid_to: f.valid_to,
        meeting_id: f.meeting_id,
        meeting_date: f.meeting_date,
        confidence: f.confidence,
        quote: f.quote,
        stage: f.stage ?? null,
        appetite: f.appetite ?? null,
      } satisfies HistoryFact;
    })
    .sort((a, b) => b.valid_from.localeCompare(a.valid_from));
  const e = ENTITIES[id] ?? { id, label: id, type: "Firm" as NodeType };
  return { entity: { id: e.id, label: e.label, type: e.type, kind: e.kind }, facts };
}

// --------------------------------------------------------------------------- query

function subFromIds(ids: string[]): Subgraph {
  const set = new Set(ids);
  const edges = FACTS.filter((f) => set.has(f.subject) && set.has(f.object)).map(edgeOf);
  return { nodes: ids.map(nodeOf), edges };
}

interface Canned {
  match: RegExp;
  build: () => QueryResponse;
}

const CANNED: Canned[] = [
  {
    match: /meridian.*(appetite|credit|chang)/i,
    build: () => ({
      strategy_used: "temporal_evolution",
      answer:
        "Meridian Capital Partners' appetite for Asia private credit has cooled over 2025. In January (m003, 14 Jan) they signalled **high** appetite, actively targeting new allocations — which led them through the Arclight Asia Credit Fund III commitment. By August (m039, 12 Aug), after that book filled up, they downgraded to **low** appetite and paused new commitments. So the current, most-recent position is low; the earlier high-appetite fact has been superseded, not deleted.",
      citations: [
        { meeting_id: "m003", date: "2025-01-14", quote: "Meridian has strong conviction in Asia private credit and is targeting new allocations" },
        { meeting_id: "m039", date: "2025-08-12", quote: "Our Asia credit book is now full post-Arclight; we're pulling back on new commitments" },
      ],
      subgraph: subFromIds(["firm-meridian", "strat-asia-private-credit", "fund-arclight-credit-iii"]),
    }),
  },
  {
    match: /(who|which lp).*(commit|arclight)/i,
    build: () => ({
      strategy_used: "point_in_time",
      answer:
        "Meridian Capital Partners committed to Arclight Asia Credit Fund III. The commitment progressed through the full cycle during 2025 — considering (m005, 4 Feb) → soft-circled (m020, 15 Apr) → committed (m028, 10 Jun) → closed (m042, 9 Sep). As of today the commitment is **closed**.",
      citations: [
        { meeting_id: "m028", date: "2025-06-10", quote: "Meridian has committed to Arclight Asia Credit Fund III" },
        { meeting_id: "m042", date: "2025-09-09", quote: "Meridian has closed its commitment to Arclight Asia Credit Fund III" },
      ],
      subgraph: subFromIds(["firm-meridian", "fund-arclight-credit-iii", "firm-arclight", "strat-asia-private-credit"]),
    }),
  },
  {
    match: /who.*(work|arclight)/i,
    build: () => ({
      strategy_used: "point_in_time",
      answer:
        "As of today, Helen Zhou works at Arclight Asia (Managing Partner). Marcus Tan previously worked at Arclight but left on 26 Aug 2025 to lead fundraising at Bright Straits Capital — so his Arclight edge is closed and a new one opened at Bright Straits.",
      citations: [
        { meeting_id: "m003", date: "2025-01-14", quote: "Helen Zhou works at Arclight Asia" },
        { meeting_id: "m041", date: "2025-08-26", quote: "Marcus Tan departs Arclight IR to lead fundraising at Bright Straits" },
      ],
      subgraph: subFromIds(["p-helen-zhou", "p-marcus-tan", "firm-arclight", "firm-brightstraits"]),
    }),
  },
  {
    match: /(sea|southeast|growth).*(fit|good|which lp|recommend|allocat)/i,
    build: () => ({
      strategy_used: "hybrid",
      answer:
        "For a SEA growth equity fund, the warmest LP historically was Lumen Insurance Group — but note their appetite flipped from **high** to **none** in July 2025 (m033), so they're currently a poor fit. Kestrel Fund-of-Funds remains active in SEA growth via its Banyan commitment. A naive vector search would surface Lumen's enthusiastic January language and rank them top; the temporal graph correctly discounts them because that fact is superseded.",
      citations: [
        { meeting_id: "m033", date: "2025-07-08", quote: "We're pausing all SEA growth deployment this cycle" },
        { meeting_id: "m007", date: "2025-02-11", quote: "SEA growth is our top thematic overweight for the year" },
      ],
      subgraph: subFromIds(["firm-lumen", "strat-sea-growth-equity", "fund-summit-growth-ii", "fund-banyan-growth-iii"]),
    }),
  },
];

export function mockQuery(question: string): QueryResponse {
  for (const c of CANNED) if (c.match.test(question)) return c.build();
  // generic fallback
  return {
    strategy_used: "hybrid",
    answer:
      "This is a mock answer (the backend isn't running yet). The real agent will classify your question, query the temporal graph and/or vector store, and return a cited answer. Try one of the example questions to see richer canned responses with an evidence subgraph.",
    citations: [
      { meeting_id: "m003", date: "2025-01-14", quote: "Meridian has strong conviction in Asia private credit and is targeting new allocations" },
    ],
    subgraph: subFromIds(["firm-meridian", "strat-asia-private-credit"]),
  };
}

// --------------------------------------------------------------------------- review queue

export function mockReviewQueue(): ReviewQueue {
  const items: ReviewItem[] = [
    {
      id: "rq-1", subject: "Blackpine Family Office", relation: "HAS_APPETITE_FOR", object: "China buyout",
      confidence: 0.71, meeting_id: "m025", meeting_date: "2025-05-12",
      quote: "Blackpine stated it is exiting China and has no appetite for China buyout",
      contradiction: true,
      contradiction_detail: "Conflicts with m023 (5 May): 'Blackpine signalled strong appetite for China buyout exposure'",
      status: "pending",
    },
    {
      id: "rq-2", subject: "Southbank Superannuation", relation: "COMMITTED_TO", object: "Jadewater China Buyout V",
      confidence: 0.68, meeting_id: "m034", meeting_date: "2025-07-07",
      quote: "Southbank walked it back — still only considering Buyout V, no commitment made",
      contradiction: true,
      contradiction_detail: "Stage regression vs m032 (1 Jul): 'Southbank confirmed it has committed to Jadewater China Buyout V'",
      status: "pending",
    },
    {
      id: "rq-3", subject: "Vantage University Endowment", relation: "HAS_APPETITE_FOR", object: "Secondaries",
      confidence: 0.74, meeting_id: "m030", meeting_date: "2025-06-16",
      quote: "Vantage has ruled out secondaries entirely for this cycle",
      contradiction: true,
      contradiction_detail: "Conflicts with m027 (10 Jun): 'Vantage expressed high appetite for secondaries this cycle'",
      status: "pending",
    },
    {
      id: "rq-4", subject: "Orient Mutual Assurance", relation: "HAS_APPETITE_FOR", object: "Infrastructure debt",
      confidence: 0.62, meeting_id: "m036", meeting_date: "2025-07-21",
      quote: "There was some interest in infra debt, though nothing firm was stated",
      contradiction: false, status: "pending",
    },
    {
      id: "rq-5", subject: "Kenji Sato", relation: "WORKS_AT", object: "Orient Mutual Assurance",
      confidence: 0.55, meeting_id: "m036", meeting_date: "2025-07-21",
      quote: "Kenji mentioned he'd been at the firm 'for a while' — role unclear from context",
      contradiction: false, status: "pending",
    },
  ];
  return { items };
}

// --------------------------------------------------------------------------- allocate

const LP_APPETITE_NOW: Record<string, { strat: string; level: string }[]> = {
  "firm-meridian": [{ strat: "strat-asia-private-credit", level: "low" }],
  "firm-tancred": [{ strat: "strat-infra-debt", level: "high" }, { strat: "strat-china-buyout", level: "low" }],
  "firm-cedargrove": [{ strat: "strat-secondaries", level: "high" }],
  "firm-lumen": [{ strat: "strat-sea-growth-equity", level: "none" }],
  "firm-goldreef": [{ strat: "strat-climate-infra", level: "high" }],
  "firm-kestrel": [{ strat: "strat-sea-growth-equity", level: "moderate" }],
  "firm-northwind": [{ strat: "strat-india-venture", level: "high" }],
  "firm-harborline": [{ strat: "strat-sea-growth-equity", level: "moderate" }],
};

const LEVEL_SCORE: Record<string, number> = { none: 0, low: 0.25, moderate: 0.6, high: 1 };

export function mockAllocate(req: AllocateRequest): AllocateResponse {
  const recs: LpRecommendation[] = Object.entries(LP_APPETITE_NOW).map(([lpId, apps]) => {
    const match = apps.find((a) => a.strat === req.strategy);
    const appetite_match = match ? LEVEL_SCORE[match.level] : 0.1;
    // deterministic-but-varied historical + warmth from id hash
    const h = hash(lpId);
    const historical_pattern = round2(0.3 + (h % 60) / 100);
    const relationship_warmth = round2(0.2 + ((h >> 3) % 70) / 100);
    const total_score = round2(
      0.5 * appetite_match + 0.3 * historical_pattern + 0.2 * relationship_warmth,
    );
    const stratLabel = ENTITIES[req.strategy]?.label ?? req.strategy;
    const explanations = [
      {
        text: match
          ? `Currently-valid appetite for ${stratLabel} is ${match.level}.`
          : `No currently-valid appetite for ${stratLabel}; scored on adjacency only.`,
        citations: [
          { meeting_id: "m003", date: "2025-01-14", quote: `${ENTITIES[lpId]?.label} appetite signal on ${stratLabel}` },
        ],
      },
      {
        text: `Has committed to ${Math.max(1, h % 4)} funds in adjacent strategies over the past 18 months.`,
        citations: [
          { meeting_id: "m028", date: "2025-06-10", quote: "prior commitment in an adjacent strategy" },
        ],
      },
      {
        text: `${Math.max(2, h % 7)} meetings in the last 6 months — relationship is ${
          relationship_warmth > 0.6 ? "warm" : "developing"
        }.`,
        citations: [],
      },
    ];
    return {
      lp_id: lpId, lp_name: ENTITIES[lpId]?.label ?? lpId, total_score,
      breakdown: { appetite_match, historical_pattern, relationship_warmth },
      explanations,
    } satisfies LpRecommendation;
  });
  recs.sort((a, b) => b.total_score - a.total_score);
  return { recommendations: recs };
}

function hash(s: string): number {
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
  return h;
}
function round2(n: number): number {
  return Math.round(n * 100) / 100;
}

// --------------------------------------------------------------------------- meetings

export function mockMeetings(): MeetingsResponse {
  const rows = [
    ["m003", "2025-01-14", "Arclight Asia × Meridian — appetite review (Asia private credit)", ["Robert Chen", "Helen Zhou"]],
    ["m005", "2025-02-04", "Arclight Asia × Meridian — Credit Fund III (considering)", ["Robert Chen", "Anita Rao", "Helen Zhou", "Marcus Tan"]],
    ["m028", "2025-06-10", "Arclight Asia × Meridian — Credit Fund III (committed)", ["Anita Rao", "Helen Zhou"]],
    ["m033", "2025-07-08", "Lumen — SEA growth appetite review", ["Siti Rahman"]],
    ["m039", "2025-08-12", "Arclight Asia × Meridian — appetite review (Asia private credit)", ["Anita Rao", "Helen Zhou"]],
    ["m042", "2025-09-09", "Arclight Asia × Meridian — Credit Fund III (closed)", ["Robert Chen", "Helen Zhou"]],
  ] as const;
  return {
    meetings: rows.map(([id, date, title, participants]) => ({
      id, date, title, participants: [...participants],
    })),
  };
}
