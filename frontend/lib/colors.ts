/**
 * Node-type colour tokens as raw hex — mirrors tailwind.config.ts `node.*`.
 * The canvas-based force graph draws with hex, not Tailwind classes, so this is the shared source
 * used by ForceGraph, GraphLegend, and any type chips.
 */
import type { FirmKind, GraphNode, NodeType } from "./types";

export const NODE_COLORS: Record<string, string> = {
  Person: "#5b8def",
  "Firm:LP": "#34d399",
  "Firm:GP": "#22d3ee",
  Fund: "#f59e0b",
  Strategy: "#c084fc",
  Geography: "#94a3b8",
  Meeting: "#fb7185",
};

export const NODE_LEGEND: { key: string; label: string; color: string }[] = [
  { key: "Person", label: "Person", color: NODE_COLORS.Person },
  { key: "Firm:LP", label: "Firm — LP", color: NODE_COLORS["Firm:LP"] },
  { key: "Firm:GP", label: "Firm — GP", color: NODE_COLORS["Firm:GP"] },
  { key: "Fund", label: "Fund", color: NODE_COLORS.Fund },
  { key: "Strategy", label: "Strategy", color: NODE_COLORS.Strategy },
  { key: "Geography", label: "Geography", color: NODE_COLORS.Geography },
  { key: "Meeting", label: "Meeting", color: NODE_COLORS.Meeting },
];

export function nodeColorKey(type: NodeType, kind?: FirmKind): string {
  if (type === "Firm") return kind === "GP" ? "Firm:GP" : "Firm:LP";
  return type;
}

export function nodeColor(node: Pick<GraphNode, "type" | "kind">): string {
  return NODE_COLORS[nodeColorKey(node.type, node.kind)] ?? "#94a3b8";
}
