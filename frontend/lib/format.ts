/** Small formatting helpers shared across pages. */

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

/** "2025-06-10" → "10 Jun 2025". Tolerant of already-parsed or malformed input. */
export function formatDate(iso?: string | null): string {
  if (!iso) return "—";
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!m) return iso;
  const [, y, mo, d] = m;
  const month = MONTHS[Number(mo) - 1] ?? mo;
  return `${Number(d)} ${month} ${y}`;
}

/** Short chip form: "Jun '25". */
export function formatMonthChip(iso?: string | null): string {
  if (!iso) return "—";
  const m = /^(\d{4})-(\d{2})/.exec(iso);
  if (!m) return iso;
  const [, y, mo] = m;
  return `${MONTHS[Number(mo) - 1] ?? mo} '${y.slice(2)}`;
}

export function formatPercent(value: number, digits = 0): string {
  return `${(value * 100).toFixed(digits)}%`;
}

/** Clamp a 0..1 score and render as a 0..100 integer. */
export function scoreOutOf100(value: number): number {
  return Math.round(Math.max(0, Math.min(1, value)) * 100);
}

export function titleCase(s: string): string {
  return s.replace(/[_-]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/** Human label for a query strategy code. */
export function strategyLabel(code: string): string {
  switch (code) {
    case "point_in_time":
      return "Point-in-time";
    case "temporal_evolution":
      return "Temporal evolution";
    case "semantic":
      return "Semantic search";
    case "hybrid":
      return "Hybrid";
    default:
      return titleCase(code);
  }
}
