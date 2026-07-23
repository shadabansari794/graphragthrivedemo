"use client";

import { CitationChip } from "@/components/chat/CitationChip";
import { scoreOutOf100 } from "@/lib/format";
import type { LpRecommendation } from "@/lib/types";
import { ScoreDecomposition } from "./ScoreDecomposition";

/** One ranked LP: rank, name, total score, the stacked score decomposition, and cited explanations. */
export function LpCard({ rec, rank }: { rec: LpRecommendation; rank: number }) {
  const total = scoreOutOf100(rec.total_score);
  return (
    <div className="rounded-xl border border-line bg-surface-raised p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <span
            className={`flex h-7 w-7 items-center justify-center rounded-lg text-sm font-semibold tabular-nums ${
              rank === 1 ? "bg-accent/20 text-accent" : "bg-surface-sunken text-ink-muted"
            }`}
          >
            {rank}
          </span>
          <div>
            <h3 className="text-sm font-semibold text-ink">{rec.lp_name}</h3>
            <p className="text-2xs text-ink-faint">{rec.lp_id}</p>
          </div>
        </div>
        <div className="text-right">
          <div className="text-xl font-semibold tabular-nums text-ink">{total}</div>
          <div className="text-2xs uppercase tracking-wide text-ink-faint">score</div>
        </div>
      </div>

      <div className="mt-4">
        <ScoreDecomposition breakdown={rec.breakdown} />
      </div>

      <div className="mt-4 space-y-2 border-t border-line pt-3">
        {rec.explanations.map((ex, i) => (
          <div key={i} className="flex flex-wrap items-center gap-1.5 text-xs text-ink-muted">
            <span>{ex.text}</span>
            {ex.citations.map((c, j) => (
              <CitationChip key={j} citation={c} index={j + 1} />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
