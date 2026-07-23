"use client";

import { ConfidenceBar } from "@/components/common/ConfidenceBar";
import { formatDate, titleCase } from "@/lib/format";
import type { ReviewItem } from "@/lib/types";

/** One pending extraction: the fact triple, confidence, source quote, contradiction warning, and
 * approve/reject actions. */
export function ReviewRow({
  item,
  busy,
  onDecision,
}: {
  item: ReviewItem;
  busy?: boolean;
  onDecision: (approved: boolean) => void;
}) {
  return (
    <div
      className={`rounded-xl border bg-surface-raised p-4 transition ${
        item.contradiction ? "border-warn/40" : "border-line"
      } ${busy ? "opacity-50" : ""}`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          {/* fact triple */}
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <span className="font-medium text-ink">{item.subject}</span>
            <span className="inline-flex items-center gap-1 rounded-md border border-line bg-surface-sunken px-1.5 py-0.5 text-2xs font-medium uppercase tracking-wide text-accent">
              {titleCase(item.relation)}
              <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M5 12h14M13 6l6 6-6 6" />
              </svg>
            </span>
            <span className="font-medium text-ink">{item.object}</span>
          </div>

          {/* source quote */}
          <blockquote className="mt-2 border-l-2 border-line pl-2.5 text-xs italic leading-relaxed text-ink-muted">
            “{item.quote}”
          </blockquote>

          {/* contradiction */}
          {item.contradiction && (
            <div className="mt-2 flex items-start gap-1.5 rounded-lg border border-warn/30 bg-warn/10 px-2.5 py-1.5 text-2xs text-warn">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="mt-px shrink-0">
                <path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" />
                <path d="M12 9v4M12 17h.01" />
              </svg>
              <span>
                <span className="font-semibold">Contradiction. </span>
                {item.contradiction_detail}
              </span>
            </div>
          )}

          {/* meta */}
          <div className="mt-2.5 flex flex-wrap items-center gap-4">
            <span className="rounded bg-surface-sunken px-1.5 py-0.5 text-2xs font-medium text-ink-muted">
              {item.meeting_id} · {formatDate(item.meeting_date)}
            </span>
            <ConfidenceBar value={item.confidence} />
          </div>
        </div>

        {/* actions */}
        <div className="flex shrink-0 flex-col gap-2">
          <button
            onClick={() => onDecision(true)}
            disabled={busy}
            className="flex items-center gap-1.5 rounded-lg border border-valid/30 bg-valid/10 px-3 py-1.5 text-xs font-medium text-valid transition hover:bg-valid/20 disabled:opacity-50"
          >
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <path d="M20 6 9 17l-5-5" />
            </svg>
            Approve
          </button>
          <button
            onClick={() => onDecision(false)}
            disabled={busy}
            className="flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-medium text-ink-muted transition hover:border-danger/40 hover:text-danger disabled:opacity-50"
          >
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <path d="M18 6 6 18M6 6l12 12" />
            </svg>
            Reject
          </button>
        </div>
      </div>
    </div>
  );
}
