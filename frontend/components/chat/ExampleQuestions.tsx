"use client";

export const EXAMPLE_QUESTIONS: { q: string; tag: string }[] = [
  { q: "How has Meridian's appetite for Asia credit changed this year?", tag: "temporal" },
  { q: "Which LPs have committed to Arclight Asia Credit Fund III?", tag: "point-in-time" },
  { q: "Who works at Arclight Asia right now?", tag: "point-in-time" },
  { q: "Which LPs are a good fit for a SEA growth equity fund?", tag: "hybrid" },
];

export function ExampleQuestions({ onPick }: { onPick: (q: string) => void }) {
  return (
    <div className="mx-auto flex max-w-xl flex-col items-center gap-5 py-10 text-center">
      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-accent/10 text-accent">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>
      </div>
      <div>
        <h2 className="text-base font-semibold text-ink">Ask the temporal graph</h2>
        <p className="mt-1 text-sm text-ink-muted">
          Answers cite the exact source meetings and show the evidence subgraph. Recency-sensitive
          questions resolve against the most-recent valid facts, not stale ones.
        </p>
      </div>
      <div className="grid w-full gap-2 sm:grid-cols-2">
        {EXAMPLE_QUESTIONS.map((ex) => (
          <button
            key={ex.q}
            onClick={() => onPick(ex.q)}
            className="group flex flex-col gap-1.5 rounded-xl border border-line bg-surface-raised p-3 text-left transition hover:border-accent/40 hover:bg-surface-sunken"
          >
            <span className="text-2xs uppercase tracking-wide text-ink-faint">{ex.tag}</span>
            <span className="text-sm text-ink-muted group-hover:text-ink">{ex.q}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
