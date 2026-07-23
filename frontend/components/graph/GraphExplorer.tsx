"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { GraphNode } from "@/lib/types";
import { ForceGraph } from "./ForceGraph";
import { GraphLegend } from "./GraphLegend";
import { MONTH_STOPS, TimeSlider } from "./TimeSlider";
import { EntityDrawer } from "@/components/entity/EntityDrawer";
import { ErrorState } from "@/components/common/ErrorState";
import { Skeleton } from "@/components/common/Skeleton";

export function GraphExplorer() {
  const params = useSearchParams();
  const [monthIndex, setMonthIndex] = useState(MONTH_STOPS.length - 1); // default: end of year
  const [committedIndex, setCommittedIndex] = useState(monthIndex);
  const [selected, setSelected] = useState<string | null>(null);

  // open the drawer if arrived via /chat?entity=…
  useEffect(() => {
    const e = params.get("entity");
    if (e) setSelected(e);
  }, [params]);

  // debounce slider → snapshot fetch so fast scrubbing doesn't thrash
  useEffect(() => {
    const t = setTimeout(() => setCommittedIndex(monthIndex), 140);
    return () => clearTimeout(t);
  }, [monthIndex]);

  const asOf = MONTH_STOPS[committedIndex];
  const fetcher = useCallback((signal: AbortSignal) => api.graphSnapshot(asOf, signal), [asOf]);
  const { data, loading, error, reload } = useApi(fetcher, [asOf]);

  const counts = useMemo(() => {
    if (!data) return { nodes: 0, edges: 0, closed: 0 };
    return {
      nodes: data.nodes.length,
      edges: data.edges.length,
      closed: data.edges.filter((e) => e.valid_to != null).length,
    };
  }, [data]);

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3 p-5">
      {/* controls */}
      <div className="flex flex-wrap items-center gap-4">
        <div className="min-w-[320px] flex-1">
          <TimeSlider index={monthIndex} onChange={setMonthIndex} loading={loading} />
        </div>
        <div className="flex items-center gap-4 text-2xs text-ink-muted">
          <Stat label="Nodes" value={counts.nodes} />
          <Stat label="Edges" value={counts.edges} />
          <Stat label="Superseded" value={counts.closed} tone="muted" />
        </div>
      </div>

      {/* graph */}
      <div className="relative min-h-0 flex-1 overflow-hidden rounded-xl border border-line bg-surface-raised">
        {error ? (
          <div className="flex h-full items-center justify-center p-8">
            <ErrorState error={error} onRetry={reload} />
          </div>
        ) : !data && loading ? (
          <div className="flex h-full items-center justify-center">
            <Skeleton className="h-40 w-40 rounded-full" />
          </div>
        ) : data && data.nodes.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-ink-faint">
            No facts valid as of {asOf}.
          </div>
        ) : (
          data && (
            <ForceGraph
              nodes={data.nodes}
              edges={data.edges}
              highlightId={selected}
              onNodeClick={(n: GraphNode) => setSelected(n.id)}
            />
          )
        )}
        <div className="pointer-events-none absolute inset-x-0 bottom-0 border-t border-line bg-surface/80 px-4 py-2 backdrop-blur">
          <GraphLegend />
        </div>
      </div>

      <EntityDrawer entityId={selected} onClose={() => setSelected(null)} />
    </div>
  );
}

function Stat({ label, value, tone }: { label: string; value: number; tone?: "muted" }) {
  return (
    <span className="flex items-baseline gap-1.5">
      <span className={`text-sm font-semibold tabular-nums ${tone ? "text-ink-faint" : "text-ink"}`}>
        {value}
      </span>
      <span className="uppercase tracking-wide text-ink-faint">{label}</span>
    </span>
  );
}
