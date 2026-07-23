"use client";

import { useCallback, useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { ReviewItem } from "@/lib/types";
import { ReviewRow } from "./ReviewRow";
import { Skeleton } from "@/components/common/Skeleton";
import { ErrorState } from "@/components/common/ErrorState";
import { EmptyState } from "@/components/common/EmptyState";

/** The review queue with optimistic approve/reject. */
export function ReviewList() {
  const fetcher = useCallback((signal: AbortSignal) => api.reviewQueue(signal), []);
  const { data, loading, error, reload } = useApi(fetcher, []);

  // local optimistic state layered over the fetched queue
  const [removed, setRemoved] = useState<Record<string, "approved" | "rejected">>({});
  const [busy, setBusy] = useState<Record<string, boolean>>({});
  const [toast, setToast] = useState<string | null>(null);

  const decide = useCallback(async (item: ReviewItem, approved: boolean) => {
    setBusy((b) => ({ ...b, [item.id]: true }));
    // optimistic removal
    setRemoved((r) => ({ ...r, [item.id]: approved ? "approved" : "rejected" }));
    try {
      await api.reviewDecision(item.id, approved);
      setToast(`${item.subject} — ${approved ? "approved" : "rejected"}`);
      setTimeout(() => setToast(null), 2200);
    } catch {
      // rollback on failure
      setRemoved((r) => {
        const next = { ...r };
        delete next[item.id];
        return next;
      });
      setToast("Couldn't save decision — restored to queue.");
      setTimeout(() => setToast(null), 2600);
    } finally {
      setBusy((b) => ({ ...b, [item.id]: false }));
    }
  }, []);

  const pending = (data?.items ?? []).filter((i) => !removed[i.id]);
  const contradictions = pending.filter((i) => i.contradiction).length;

  return (
    <div className="min-h-0 flex-1 overflow-y-auto px-8 py-6">
      <div className="mx-auto max-w-3xl">
        {loading && (
          <div className="space-y-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <Skeleton key={i} className="h-36 w-full" />
            ))}
          </div>
        )}

        {error && <ErrorState error={error} onRetry={reload} />}

        {data && !loading && pending.length === 0 && (
          <EmptyState
            title="Queue clear — nothing awaiting review"
            icon={
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <path d="M9 11l3 3L22 4" />
                <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
              </svg>
            }
          >
            Extractions with confidence ≥ 0.8 and no contradiction auto-commit to the graph. Anything
            <span className="text-ink"> uncertain or conflicting</span> lands here for a human to
            confirm — because in a high-trust domain like private-markets allocation, a wrong fact is
            far more costly than a slow one. Accuracy over creativity.
          </EmptyState>
        )}

        {data && !loading && pending.length > 0 && (
          <>
            <div className="mb-4 flex items-center justify-between">
              <p className="text-sm text-ink-muted">
                <span className="font-semibold text-ink">{pending.length}</span> awaiting review
                {contradictions > 0 && (
                  <>
                    {" · "}
                    <span className="font-semibold text-warn">{contradictions}</span> flagged as
                    contradictions
                  </>
                )}
              </p>
            </div>
            <div className="space-y-3">
              {pending.map((item) => (
                <ReviewRow
                  key={item.id}
                  item={item}
                  busy={busy[item.id]}
                  onDecision={(approved) => decide(item, approved)}
                />
              ))}
            </div>
          </>
        )}
      </div>

      {toast && (
        <div className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2 animate-fade-in rounded-lg border border-line bg-surface-raised px-4 py-2 text-xs text-ink shadow-lg">
          {toast}
        </div>
      )}
    </div>
  );
}
