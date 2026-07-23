"use client";

import { useCallback } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import { nodeColor } from "@/lib/colors";
import { titleCase } from "@/lib/format";
import { Skeleton } from "@/components/common/Skeleton";
import { ErrorState } from "@/components/common/ErrorState";
import { FactTimeline } from "./FactTimeline";

/** Right-side drawer showing an entity's fact history as a vertical timeline. */
export function EntityDrawer({ entityId, onClose }: { entityId: string | null; onClose: () => void }) {
  const fetcher = useCallback(
    (signal: AbortSignal) => api.entityHistory(entityId as string, signal),
    [entityId],
  );
  const { data, loading, error, reload } = useApi(fetcher, [entityId]);

  const open = entityId != null;

  return (
    <>
      {/* scrim */}
      <div
        className={`fixed inset-0 z-30 bg-black/40 transition-opacity ${
          open ? "opacity-100" : "pointer-events-none opacity-0"
        }`}
        onClick={onClose}
      />
      {/* panel */}
      <aside
        className={`fixed right-0 top-0 z-40 flex h-full w-[420px] max-w-[92vw] flex-col border-l border-line bg-surface shadow-2xl transition-transform duration-200 ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="flex items-start justify-between border-b border-line px-5 py-4">
          <div className="min-w-0">
            {data ? (
              <>
                <div className="flex items-center gap-2">
                  <span
                    className="h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: nodeColor(data.entity) }}
                  />
                  <h2 className="truncate text-base font-semibold text-ink">{data.entity.label}</h2>
                </div>
                <p className="mt-0.5 text-2xs text-ink-faint">
                  {data.entity.kind ? `${data.entity.kind} · ` : ""}
                  {titleCase(data.entity.type)} · {data.facts.length} facts
                </p>
              </>
            ) : (
              <Skeleton className="h-5 w-40" />
            )}
          </div>
          <button
            onClick={onClose}
            className="rounded-md p-1 text-ink-faint transition hover:bg-surface-sunken hover:text-ink"
            aria-label="Close"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18 6 6 18M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
          {loading && (
            <div className="space-y-3">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-20 w-full" />
              ))}
            </div>
          )}
          {error && <ErrorState error={error} onRetry={reload} compact />}
          {data && !loading && <FactTimeline facts={data.facts} />}
        </div>
      </aside>
    </>
  );
}
