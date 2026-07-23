/**
 * Shared API types — the single source of truth for the backend contract.
 * Node/edge shapes are reused by both /query subgraphs and /graph/snapshot.
 */

export type NodeType =
  | "Person"
  | "Firm"
  | "Fund"
  | "Strategy"
  | "Geography"
  | "Meeting";

/** A firm's kind is carried on the node so the graph can colour LP vs GP distinctly. */
export type FirmKind = "LP" | "GP";

export interface GraphNode {
  id: string;
  label: string;
  type: NodeType;
  /** present when type === "Firm" */
  kind?: FirmKind;
}

export interface GraphEdge {
  source: string;
  target: string;
  type: string;
  valid_from?: string | null;
  /** when set, the fact is superseded → rendered dashed + muted everywhere */
  valid_to?: string | null;
}

export interface Subgraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

// ---- /query ----

export interface Citation {
  meeting_id: string;
  date: string;
  quote: string;
}

export type QueryStrategy =
  | "point_in_time"
  | "temporal_evolution"
  | "semantic"
  | "hybrid"
  | string;

export interface QueryResponse {
  answer: string;
  citations: Citation[];
  strategy_used: QueryStrategy;
  subgraph: Subgraph;
}

// ---- /graph/snapshot ----

export interface GraphSnapshot {
  nodes: GraphNode[];
  edges: GraphEdge[];
  as_of?: string;
}

// ---- /entity/{id}/history ----

export interface HistoryFact {
  relation: string;
  target: string;
  target_id?: string;
  valid_from: string;
  valid_to?: string | null;
  meeting_id: string;
  meeting_date: string;
  confidence: number;
  quote: string;
  stage?: string | null;
  appetite?: string | null;
}

export interface EntityHistory {
  entity: { id: string; label: string; type: NodeType; kind?: FirmKind };
  facts: HistoryFact[];
}

// ---- /review-queue ----

export interface ReviewItem {
  id: string;
  subject: string;
  relation: string;
  object: string;
  confidence: number;
  quote: string;
  meeting_id: string;
  meeting_date: string;
  contradiction?: boolean;
  contradiction_detail?: string | null;
  status?: "pending" | "approved" | "rejected";
}

export interface ReviewQueue {
  items: ReviewItem[];
}

export interface ReviewDecisionResponse {
  id: string;
  status: "approved" | "rejected";
}

// ---- /allocate ----

export interface ScoreBreakdown {
  appetite_match: number;
  historical_pattern: number;
  relationship_warmth: number;
}

export interface AllocationExplanation {
  text: string;
  citations: Citation[];
}

export interface LpRecommendation {
  lp_id: string;
  lp_name: string;
  total_score: number;
  breakdown: ScoreBreakdown;
  explanations: AllocationExplanation[];
}

export interface AllocateRequest {
  strategy: string;
  geography: string;
  fund_size: number;
}

export interface AllocateResponse {
  recommendations: LpRecommendation[];
}

// ---- /meetings ----

export interface MeetingSummary {
  id: string;
  date: string;
  title: string;
  participants: string[];
}

export interface MeetingsResponse {
  meetings: MeetingSummary[];
}
