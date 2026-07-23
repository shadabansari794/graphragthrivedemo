"use client";

import { formatMonthChip } from "@/lib/format";
import type { Citation } from "@/lib/types";

/** Clickable inline citation chip: `⟢ m003 · Jan '25`. Opens the evidence panel to this source. */
export function CitationChip({
  citation,
  index,
  active,
  onClick,
}: {
  citation: Citation;
  index: number;
  active?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      onClick={onClick}
      title={citation.quote}
      className={`inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-2xs font-medium transition ${
        active
          ? "border-accent/50 bg-accent/15 text-accent"
          : "border-line bg-surface-sunken text-ink-muted hover:border-accent/40 hover:text-ink"
      }`}
    >
      <span className="tabular-nums text-ink-faint">{index}</span>
      <span className="text-ink">{citation.meeting_id}</span>
      <span className="text-ink-faint">·</span>
      {formatMonthChip(citation.date)}
    </button>
  );
}
