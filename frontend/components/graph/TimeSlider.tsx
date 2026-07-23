"use client";

import { useEffect, useRef } from "react";
import { formatMonthChip } from "@/lib/format";

/** Month-end dates across the 12-month simulated window (Jan–Dec 2025). */
export const MONTH_STOPS: string[] = [
  "2025-01-31", "2025-02-28", "2025-03-31", "2025-04-30",
  "2025-05-31", "2025-06-30", "2025-07-31", "2025-08-31",
  "2025-09-30", "2025-10-31", "2025-11-30", "2025-12-31",
];

/**
 * The demo's centrepiece control: scrub month-by-month and the graph refetches the as-of snapshot,
 * so edges visibly open and close. Includes play/pause to auto-advance through the year.
 */
export function TimeSlider({
  index,
  onChange,
  loading,
}: {
  index: number;
  onChange: (i: number) => void;
  loading?: boolean;
}) {
  const playing = useRef(false);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const indexRef = useRef(index);
  indexRef.current = index;

  const stop = () => {
    playing.current = false;
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
  };

  // stop autoplay on unmount
  useEffect(() => stop, []);

  const togglePlay = () => {
    if (playing.current) {
      stop();
      return;
    }
    playing.current = true;
    timer.current = setInterval(() => {
      const next = indexRef.current + 1;
      if (next >= MONTH_STOPS.length) {
        stop();
        return;
      }
      onChange(next);
    }, 1100);
  };

  return (
    <div className="flex items-center gap-4 rounded-xl border border-line bg-surface-raised px-4 py-3">
      <button
        onClick={togglePlay}
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-accent/15 text-accent transition hover:bg-accent/25"
        aria-label="Play timeline"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
          <path d="M8 5v14l11-7z" />
        </svg>
      </button>

      <div className="flex min-w-0 flex-1 flex-col gap-1.5">
        <div className="flex items-center justify-between">
          <span className="text-2xs font-medium uppercase tracking-wide text-ink-faint">
            As of
          </span>
          <span className="flex items-center gap-2 text-sm font-semibold tabular-nums text-ink">
            {formatMonthChip(MONTH_STOPS[index])}
            {loading && (
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent" aria-label="loading" />
            )}
          </span>
        </div>
        <input
          type="range"
          className="time-slider w-full"
          min={0}
          max={MONTH_STOPS.length - 1}
          value={index}
          onChange={(e) => {
            stop();
            onChange(Number(e.target.value));
          }}
        />
        <div className="flex justify-between px-0.5">
          {MONTH_STOPS.map((m, i) => (
            <span
              key={m}
              className={`text-[9px] tabular-nums ${
                i === index ? "text-accent" : "text-ink-faint"
              }`}
            >
              {m.slice(5, 7)}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
