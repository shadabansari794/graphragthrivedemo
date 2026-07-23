import { NODE_LEGEND } from "@/lib/colors";

/** Node-type colour key + the dashed = superseded convention. */
export function GraphLegend({ className = "" }: { className?: string }) {
  return (
    <div className={`flex flex-wrap items-center gap-x-3 gap-y-1.5 ${className}`}>
      {NODE_LEGEND.map((l) => (
        <span key={l.key} className="inline-flex items-center gap-1.5 text-2xs text-ink-muted">
          <span className="h-2 w-2 rounded-full" style={{ backgroundColor: l.color }} />
          {l.label}
        </span>
      ))}
      <span className="inline-flex items-center gap-1.5 text-2xs text-ink-muted">
        <svg width="18" height="6" className="opacity-70">
          <line x1="0" y1="3" x2="18" y2="3" stroke="#94a3b8" strokeWidth="1" strokeDasharray="4 3" />
        </svg>
        Superseded fact
      </span>
    </div>
  );
}
