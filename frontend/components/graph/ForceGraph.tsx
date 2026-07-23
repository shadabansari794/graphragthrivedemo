"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useRef, useState } from "react";
import type { GraphEdge, GraphNode } from "@/lib/types";
import { nodeColor } from "@/lib/colors";

// react-force-graph-2d touches `window` → must be client-only.
const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), { ssr: false });

interface FGNode extends GraphNode {
  x?: number;
  y?: number;
}
interface FGLink extends GraphEdge {
  superseded: boolean;
}

interface Props {
  nodes: GraphNode[];
  edges: GraphEdge[];
  onNodeClick?: (node: GraphNode) => void;
  highlightId?: string | null;
  /** shrink labels/nodes for the compact evidence panel */
  compact?: boolean;
}

/**
 * Responsive 2D force graph. Keeps a persistent map of node objects keyed by id so that when the
 * data changes (e.g. the time-slider refetches a new snapshot) surviving nodes retain their
 * positions and only the delta animates — edges appearing/closing rather than the whole graph
 * reheating. Superseded facts (edge.valid_to set) draw dashed and muted.
 */
export function ForceGraph({ nodes, edges, onNodeClick, highlightId, compact }: Props) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const fgRef = useRef<any>(null);
  const nodeCache = useRef<Map<string, FGNode>>(new Map());
  const [size, setSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      const r = entries[0].contentRect;
      setSize({ width: Math.floor(r.width), height: Math.floor(r.height) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const graphData = useMemo(() => {
    const cache = nodeCache.current;
    const seen = new Set<string>();
    const fgNodes: FGNode[] = nodes.map((n) => {
      seen.add(n.id);
      const existing = cache.get(n.id);
      if (existing) {
        Object.assign(existing, n); // update label/type/kind, keep x/y
        return existing;
      }
      const created: FGNode = { ...n };
      cache.set(n.id, created);
      return created;
    });
    // prune nodes no longer present so the cache doesn't grow unbounded
    for (const id of [...cache.keys()]) if (!seen.has(id)) cache.delete(id);

    const fgLinks: FGLink[] = edges.map((e) => ({
      ...e,
      superseded: e.valid_to != null,
    }));
    return { nodes: fgNodes, links: fgLinks };
  }, [nodes, edges]);

  useEffect(() => {
    // gentle charge so clusters don't fly apart in the small panel
    if (fgRef.current?.d3Force) {
      fgRef.current.d3Force("charge")?.strength(compact ? -60 : -120);
    }
  }, [compact, graphData]);

  const baseR = compact ? 3.2 : 4.2;

  return (
    <div ref={wrapRef} className="h-full w-full">
      {size.width > 0 && (
        <ForceGraph2D
          ref={fgRef}
          width={size.width}
          height={size.height}
          graphData={graphData as any}
          cooldownTicks={80}
          nodeRelSize={baseR}
          nodeColor={(n: any) => nodeColor(n)}
          nodeVal={(n: any) => (n.id === highlightId ? 3 : 1)}
          linkColor={(l: any) =>
            l.superseded ? "rgba(148,155,168,0.28)" : "rgba(148,155,168,0.55)"
          }
          linkLineDash={(l: any) => (l.superseded ? [4, 3] : null)}
          linkDirectionalArrowLength={compact ? 2.5 : 3.5}
          linkDirectionalArrowRelPos={0.9}
          linkWidth={(l: any) => (l.superseded ? 0.6 : 1)}
          onNodeClick={(n: any) => onNodeClick?.(n)}
          onNodeHover={(n: any) => {
            if (wrapRef.current) wrapRef.current.style.cursor = n ? "pointer" : "default";
          }}
          nodeCanvasObjectMode={() => "after"}
          nodeCanvasObject={(node: any, ctx: CanvasRenderingContext2D, scale: number) => {
            const label: string = node.label ?? node.id;
            const isHi = node.id === highlightId;
            const fontSize = (compact ? 3.4 : 4) ;
            // node dot
            const r = (isHi ? baseR * 1.5 : baseR) ;
            ctx.beginPath();
            ctx.arc(node.x, node.y, r, 0, 2 * Math.PI);
            ctx.fillStyle = nodeColor(node);
            ctx.fill();
            if (isHi) {
              ctx.lineWidth = 1.2;
              ctx.strokeStyle = "rgba(255,255,255,0.85)";
              ctx.stroke();
            }
            // label (only when zoomed in enough, to reduce clutter)
            if (scale > 1.3 || isHi) {
              ctx.font = `${fontSize}px Inter, sans-serif`;
              ctx.textAlign = "center";
              ctx.textBaseline = "top";
              ctx.fillStyle = "rgba(233,235,240,0.82)";
              ctx.fillText(label, node.x, node.y + r + 1);
            }
          }}
          nodePointerAreaPaint={(node: any, color: string, ctx: CanvasRenderingContext2D) => {
            ctx.beginPath();
            ctx.arc(node.x, node.y, baseR + 3, 0, 2 * Math.PI);
            ctx.fillStyle = color;
            ctx.fill();
          }}
        />
      )}
    </div>
  );
}
