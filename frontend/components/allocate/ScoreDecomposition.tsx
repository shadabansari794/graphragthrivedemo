import type { ScoreBreakdown } from "@/lib/types";

/** Weights the allocation score combines its three components with (mirrors the backend). */
export const WEIGHTS = {
  appetite_match: 0.5,
  historical_pattern: 0.3,
  relationship_warmth: 0.2,
} as const;

const SEGMENTS: { key: keyof ScoreBreakdown; label: string; color: string }[] = [
  { key: "appetite_match", label: "Appetite match", color: "#5b8def" },
  { key: "historical_pattern", label: "Historical pattern", color: "#22d3ee" },
  { key: "relationship_warmth", label: "Relationship warmth", color: "#34d399" },
];

/** Horizontal stacked bar: each segment's width is its weighted *contribution* to the total score,
 * so the segments literally add up to the score shown on the card. */
export function ScoreDecomposition({ breakdown }: { breakdown: ScoreBreakdown }) {
  return (
    <div className="space-y-2">
      <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-surface-sunken">
        {SEGMENTS.map((s) => {
          const contribution = breakdown[s.key] * WEIGHTS[s.key];
          return (
            <span
              key={s.key}
              className="h-full first:rounded-l-full"
              style={{ width: `${contribution * 100}%`, backgroundColor: s.color }}
              title={`${s.label}: ${(breakdown[s.key] * 100).toFixed(0)}% × ${WEIGHTS[s.key]}`}
            />
          );
        })}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1">
        {SEGMENTS.map((s) => (
          <span key={s.key} className="inline-flex items-center gap-1.5 text-2xs text-ink-muted">
            <span className="h-2 w-2 rounded-sm" style={{ backgroundColor: s.color }} />
            {s.label}
            <span className="font-semibold tabular-nums text-ink">
              {Math.round(breakdown[s.key] * 100)}
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}
