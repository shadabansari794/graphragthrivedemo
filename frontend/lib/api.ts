/**
 * Typed client for the TemporalMind FastAPI backend.
 *
 * Every method has typed request/response, an abortable timeout, and throws a typed `ApiError` so
 * pages can distinguish "backend unreachable" from a real HTTP error and render graceful states.
 */
import type {
  AllocateRequest,
  AllocateResponse,
  EntityHistory,
  GraphSnapshot,
  MeetingsResponse,
  QueryResponse,
  ReviewDecisionResponse,
  ReviewQueue,
} from "./types";
import {
  mockAllocate,
  mockHistory,
  mockMeetings,
  mockQuery,
  mockReviewQueue,
  mockSnapshot,
} from "./mock";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE?.replace(/\/$/, "") || "http://localhost:8000";

/** Set NEXT_PUBLIC_FORCE_MOCK=1 to always use mock data (skip the backend entirely). */
const FORCE_MOCK = process.env.NEXT_PUBLIC_FORCE_MOCK === "1";

const DEFAULT_TIMEOUT_MS = 30_000;
// Shorter timeout when we're probing a possibly-down backend so mock fallback feels instant.
const PROBE_TIMEOUT_MS = 1_200;

/**
 * Tracks whether the real backend has been seen. `null` = unknown (probe on next call),
 * `false` = confirmed down (serve mock immediately), `true` = up (use real API).
 * Subscribers (a banner) are notified on change.
 */
let backendUp: boolean | null = FORCE_MOCK ? false : null;
const listeners = new Set<(usingMock: boolean) => void>();

export function onMockModeChange(fn: (usingMock: boolean) => void): () => void {
  listeners.add(fn);
  fn(backendUp === false);
  return () => listeners.delete(fn);
}
export function isUsingMock(): boolean {
  return backendUp === false;
}
function setBackend(up: boolean) {
  if (backendUp !== up) {
    backendUp = up;
    listeners.forEach((fn) => fn(!up));
  }
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly kind: "http" | "network" | "timeout" | "parse",
    readonly detail?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }

  /** True when the backend couldn't be reached at all (down / CORS / DNS / timeout). */
  get unreachable(): boolean {
    return this.kind === "network" || this.kind === "timeout";
  }
}

interface RequestOptions {
  method?: "GET" | "POST";
  body?: unknown;
  timeoutMs?: number;
  signal?: AbortSignal;
}

async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, timeoutMs = DEFAULT_TIMEOUT_MS, signal } = opts;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  // chain an externally-provided signal into our controller
  if (signal) {
    if (signal.aborted) controller.abort();
    else signal.addEventListener("abort", () => controller.abort(), { once: true });
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
      cache: "no-store",
    });
  } catch (err) {
    clearTimeout(timer);
    if (controller.signal.aborted) {
      throw new ApiError("Request timed out", 0, "timeout", err);
    }
    throw new ApiError(
      `Cannot reach the backend at ${API_BASE}. Is it running?`,
      0,
      "network",
      err,
    );
  }
  clearTimeout(timer);

  if (!res.ok) {
    let detail: unknown;
    try {
      detail = await res.json();
    } catch {
      detail = await res.text().catch(() => undefined);
    }
    const message =
      (detail && typeof detail === "object" && "detail" in detail
        ? String((detail as { detail: unknown }).detail)
        : undefined) || `Request failed (${res.status})`;
    throw new ApiError(message, res.status, "http", detail);
  }

  try {
    return (await res.json()) as T;
  } catch (err) {
    throw new ApiError("Malformed response from backend", res.status, "parse", err);
  }
}

/**
 * Reachability is probed once per session against the cheap `/health` endpoint, so slow
 * LLM-backed endpoints (e.g. `/query`) never eat the short probe timeout and false-flag
 * the backend as down.
 */
let probePromise: Promise<void> | null = null;
function ensureProbed(): Promise<void> {
  if (backendUp !== null) return Promise.resolve();
  if (!probePromise) {
    probePromise = request<{ status: string }>("/health", { timeoutMs: PROBE_TIMEOUT_MS })
      .then(() => setBackend(true))
      .catch((err) => {
        if (err instanceof ApiError && err.unreachable) setBackend(false);
        // reachable-but-erroring (e.g. 500) still counts as up; real calls surface the error
        else setBackend(true);
      });
  }
  return probePromise;
}

/** Small delay so mock responses still exercise the loading skeletons. */
function simulate<T>(produce: () => T): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(produce()), 220));
}

/**
 * Attempt the real backend; on unreachable (down/CORS/timeout) fall back to mock and remember that
 * the backend is down for the rest of the session. Real HTTP errors still propagate.
 */
async function resilient<T>(real: () => Promise<T>, mock: () => T): Promise<T> {
  await ensureProbed();
  if (backendUp === false) return simulate(mock);
  try {
    const res = await real();
    setBackend(true);
    return res;
  } catch (err) {
    if (err instanceof ApiError && err.unreachable) {
      setBackend(false);
      return simulate(mock);
    }
    throw err;
  }
}

export const api = {
  query: (question: string, signal?: AbortSignal) =>
    resilient(
      () =>
        request<QueryResponse>("/query", {
          method: "POST",
          body: { question },
          signal,

        }),
      () => mockQuery(question),
    ),

  graphSnapshot: (asOf: string, signal?: AbortSignal) =>
    resilient(
      () =>
        request<GraphSnapshot>(`/graph/snapshot?as_of=${encodeURIComponent(asOf)}`, {
          signal,

        }),
      () => mockSnapshot(asOf),
    ),

  entityHistory: (id: string, signal?: AbortSignal) =>
    resilient(
      () =>
        request<EntityHistory>(`/entity/${encodeURIComponent(id)}/history`, {
          signal,

        }),
      () => mockHistory(id),
    ),

  reviewQueue: (signal?: AbortSignal) =>
    resilient(
      () => request<ReviewQueue>("/review-queue", { signal }),
      () => mockReviewQueue(),
    ),

  reviewDecision: (id: string, approved: boolean, signal?: AbortSignal) =>
    resilient(
      () =>
        request<ReviewDecisionResponse>(`/review-queue/${encodeURIComponent(id)}/decision`, {
          method: "POST",
          body: { approved },
          signal,

        }),
      () => ({ id, status: approved ? ("approved" as const) : ("rejected" as const) }),
    ),

  allocate: (req: AllocateRequest, signal?: AbortSignal) =>
    resilient(
      () =>
        request<AllocateResponse>("/allocate", {
          method: "POST",
          body: req,
          signal,

        }),
      () => mockAllocate(req),
    ),

  meetings: (signal?: AbortSignal) =>
    resilient(
      () => request<MeetingsResponse>("/meetings", { signal }),
      () => mockMeetings(),
    ),
};

export type Api = typeof api;
