import type { ApiError } from "@/lib/api";

/**
 * Graceful failure surface. Distinguishes "backend unreachable" (the common demo case — backend not
 * started) from a real HTTP error, and offers a retry.
 */
export function ErrorState({
  error,
  onRetry,
  compact = false,
}: {
  error: ApiError;
  onRetry?: () => void;
  compact?: boolean;
}) {
  const unreachable = error.unreachable;
  return (
    <div
      className={`flex flex-col items-center justify-center gap-3 rounded-xl border border-line bg-surface-raised text-center ${
        compact ? "p-6" : "p-12"
      }`}
      role="alert"
    >
      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-danger/10 text-danger">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 9v4M12 17h.01M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" />
        </svg>
      </div>
      <div>
        <p className="text-sm font-medium text-ink">
          {unreachable ? "Backend unreachable" : "Something went wrong"}
        </p>
        <p className="mt-1 max-w-sm text-xs text-ink-muted">
          {unreachable
            ? "The TemporalMind API isn't responding. Start it with `uvicorn api.main:app --reload` on :8000."
            : error.message}
        </p>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-1 rounded-md border border-line bg-surface px-3 py-1.5 text-xs font-medium text-ink transition hover:bg-surface-sunken"
        >
          Try again
        </button>
      )}
    </div>
  );
}
