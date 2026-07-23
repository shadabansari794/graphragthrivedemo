/** Compact confidence meter. Colour shifts from amber (low) to accent (high). */
export function ConfidenceBar({ value, width = "w-24" }: { value: number; width?: string }) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  const tone = pct >= 80 ? "bg-accent" : pct >= 65 ? "bg-warn" : "bg-danger";
  return (
    <div className="flex items-center gap-2">
      <span className={`h-1.5 overflow-hidden rounded-full bg-surface-sunken ${width}`}>
        <span className={`block h-full rounded-full ${tone}`} style={{ width: `${pct}%` }} />
      </span>
      <span className="text-2xs tabular-nums text-ink-muted">{pct}%</span>
    </div>
  );
}
