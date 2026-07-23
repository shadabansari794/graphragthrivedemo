import { Badge } from "@/components/common/Badge";
import { strategyLabel } from "@/lib/format";
import type { QueryStrategy } from "@/lib/types";

const TONE: Record<string, "accent" | "warn" | "valid" | "neutral"> = {
  point_in_time: "accent",
  temporal_evolution: "warn",
  semantic: "valid",
  hybrid: "neutral",
};

/** Small badge showing which retrieval strategy the agent's router chose. */
export function StrategyBadge({ strategy }: { strategy: QueryStrategy }) {
  return (
    <Badge tone={TONE[strategy] ?? "neutral"}>
      <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
        <path d="M3 12h4l3 8 4-16 3 8h4" />
      </svg>
      {strategyLabel(strategy)}
    </Badge>
  );
}
