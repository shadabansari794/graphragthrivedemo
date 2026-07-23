"use client";

import { Badge } from "@/components/common/Badge";
import { formatDate, titleCase } from "@/lib/format";
import type { HistoryFact } from "@/lib/types";

/** Vertical timeline of an entity's facts — each with relation, target, validity, source, confidence. */
export function FactTimeline({ facts }: { facts: HistoryFact[] }) {
  if (facts.length === 0) {
    return <p className="px-1 py-6 text-xs text-ink-faint">No recorded facts for this entity.</p>;
  }
  return (
    <ol className="relative space-y-4 pl-4">
      <span className="absolute left-[3px] top-1 h-full w-px bg-line" aria-hidden />
      {facts.map((f, i) => {
        const open = f.valid_to == null;
        return (
          <li key={i} className="relative">
            <span
              className={`absolute -left-[13px] top-1 h-2 w-2 rounded-full ring-2 ring-surface ${
                open ? "bg-valid" : "bg-ink-faint"
              }`}
              aria-hidden
            />
            <div className="rounded-lg border border-line bg-surface-raised p-3">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-2xs font-medium uppercase tracking-wide text-accent">
                  {titleCase(f.relation)}
                </span>
                <span className="text-sm font-medium text-ink">{f.target}</span>
                {f.stage && <Badge tone="accent">{f.stage}</Badge>}
                {f.appetite && <Badge tone="neutral">appetite: {f.appetite}</Badge>}
              </div>

              <div className="mt-1.5 flex items-center gap-2 text-2xs text-ink-muted">
                <span className="tabular-nums">{formatDate(f.valid_from)}</span>
                <span className="text-ink-faint">→</span>
                {open ? (
                  <Badge tone="valid">current</Badge>
                ) : (
                  <span className="tabular-nums">{formatDate(f.valid_to)}</span>
                )}
              </div>

              <blockquote className="mt-2 border-l-2 border-line pl-2 text-xs italic leading-relaxed text-ink-muted">
                “{f.quote}”
              </blockquote>

              <div className="mt-2 flex items-center justify-between text-2xs text-ink-faint">
                <span className="rounded bg-surface-sunken px-1.5 py-0.5 font-medium text-ink-muted">
                  {f.meeting_id} · {formatDate(f.meeting_date)}
                </span>
                <span className="flex items-center gap-1">
                  <span className="h-1 w-10 overflow-hidden rounded-full bg-surface-sunken">
                    <span
                      className="block h-full rounded-full bg-accent"
                      style={{ width: `${Math.round(f.confidence * 100)}%` }}
                    />
                  </span>
                  {Math.round(f.confidence * 100)}%
                </span>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
