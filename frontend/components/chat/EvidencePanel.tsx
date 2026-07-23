"use client";

import { ForceGraph } from "@/components/graph/ForceGraph";
import { GraphLegend } from "@/components/graph/GraphLegend";
import { formatDate } from "@/lib/format";
import type { Citation, GraphNode, Subgraph } from "@/lib/types";

/**
 * Right-hand evidence panel: the selected citation's source quote + meeting metadata on top, and the
 * answer's evidence subgraph below (dashed edges = superseded facts).
 */
export function EvidencePanel({
  subgraph,
  citation,
  onNodeClick,
  highlightId,
}: {
  subgraph: Subgraph | null;
  citation: Citation | null;
  onNodeClick?: (node: GraphNode) => void;
  highlightId?: string | null;
}) {
  const hasGraph = subgraph && subgraph.nodes.length > 0;
  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-line px-5 py-3">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-faint">Evidence</h3>
      </div>

      {/* selected citation */}
      <div className="border-b border-line px-5 py-4">
        {citation ? (
          <div className="animate-fade-in space-y-2">
            <div className="flex items-center gap-2 text-2xs text-ink-faint">
              <span className="rounded bg-surface-sunken px-1.5 py-0.5 font-medium text-ink-muted">
                {citation.meeting_id}
              </span>
              <span>{formatDate(citation.date)}</span>
            </div>
            <blockquote className="border-l-2 border-accent/50 pl-3 text-sm italic leading-relaxed text-ink-muted">
              “{citation.quote}”
            </blockquote>
          </div>
        ) : (
          <p className="text-xs text-ink-faint">
            Click a citation chip under an answer to see its source quote and meeting.
          </p>
        )}
      </div>

      {/* subgraph */}
      <div className="relative min-h-0 flex-1">
        {hasGraph ? (
          <ForceGraph
            nodes={subgraph!.nodes}
            edges={subgraph!.edges}
            onNodeClick={onNodeClick}
            highlightId={highlightId}
            compact
          />
        ) : (
          <div className="flex h-full items-center justify-center px-6 text-center text-xs text-ink-faint">
            The evidence subgraph for each answer appears here.
          </div>
        )}
        {hasGraph && (
          <div className="pointer-events-none absolute inset-x-0 bottom-0 border-t border-line bg-surface/80 px-4 py-2 backdrop-blur">
            <GraphLegend />
          </div>
        )}
      </div>
    </div>
  );
}
