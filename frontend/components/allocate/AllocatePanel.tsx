"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { AllocateRequest, AllocateResponse } from "@/lib/types";
import { AllocateForm } from "./AllocateForm";
import { LpCard } from "./LpCard";
import { Skeleton } from "@/components/common/Skeleton";
import { ErrorState } from "@/components/common/ErrorState";
import { EmptyState } from "@/components/common/EmptyState";

export function AllocatePanel() {
  const [result, setResult] = useState<AllocateResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [submitted, setSubmitted] = useState(false);

  async function run(req: AllocateRequest) {
    setBusy(true);
    setError(null);
    setSubmitted(true);
    try {
      setResult(await api.allocate(req));
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(String(err), 0, "network"));
      setResult(null);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-0 flex-1 overflow-y-auto px-8 py-6">
      <div className="mx-auto max-w-3xl space-y-6">
        <AllocateForm onSubmit={run} busy={busy} />

        {busy && (
          <div className="space-y-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <Skeleton key={i} className="h-40 w-full" />
            ))}
          </div>
        )}

        {error && !busy && <ErrorState error={error} onRetry={() => setError(null)} />}

        {!submitted && !busy && (
          <EmptyState
            title="Rank LPs for a prospective fund"
            icon={
              <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <line x1="12" y1="20" x2="12" y2="10" />
                <line x1="18" y1="20" x2="18" y2="4" />
                <line x1="6" y1="20" x2="6" y2="16" />
              </svg>
            }
          >
            Pick a strategy, geography, and fund size. Each LP is scored on currently-valid appetite,
            historical commitments to similar strategies, and relationship warmth — with the source
            facts cited. Superseded appetite (e.g. an LP that has since pulled back) is correctly
            discounted.
          </EmptyState>
        )}

        {result && !busy && (
          <div className="space-y-3">
            <p className="text-sm text-ink-muted">
              <span className="font-semibold text-ink">{result.recommendations.length}</span> LPs
              ranked by fit
            </p>
            {result.recommendations.map((rec, i) => (
              <LpCard key={rec.lp_id} rec={rec} rank={i + 1} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
