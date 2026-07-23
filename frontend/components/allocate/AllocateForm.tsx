"use client";

import { useState } from "react";
import type { AllocateRequest } from "@/lib/types";

const STRATEGIES = [
  ["strat-asia-private-credit", "Asia private credit"],
  ["strat-infra-debt", "Infrastructure debt"],
  ["strat-secondaries", "Secondaries"],
  ["strat-sea-growth-equity", "SEA growth equity"],
  ["strat-india-venture", "India venture"],
  ["strat-china-buyout", "China buyout"],
  ["strat-climate-infra", "Climate infrastructure"],
] as const;

const GEOGRAPHIES = [
  ["geo-apac", "APAC"],
  ["geo-sea", "Southeast Asia"],
  ["geo-global", "Global"],
  ["geo-india", "India"],
  ["geo-china", "China"],
] as const;

export function AllocateForm({
  onSubmit,
  busy,
}: {
  onSubmit: (req: AllocateRequest) => void;
  busy?: boolean;
}) {
  const [strategy, setStrategy] = useState<string>(STRATEGIES[0][0]);
  const [geography, setGeography] = useState<string>(GEOGRAPHIES[0][0]);
  const [fundSize, setFundSize] = useState<number>(750);

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit({ strategy, geography, fund_size: fundSize });
      }}
      className="grid grid-cols-1 gap-4 rounded-xl border border-line bg-surface-raised p-5 sm:grid-cols-[1fr_1fr_auto_auto] sm:items-end"
    >
      <Field label="Strategy">
        <select
          value={strategy}
          onChange={(e) => setStrategy(e.target.value)}
          className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink focus:border-accent/50 focus:outline-none"
        >
          {STRATEGIES.map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </select>
      </Field>

      <Field label="Geography">
        <select
          value={geography}
          onChange={(e) => setGeography(e.target.value)}
          className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink focus:border-accent/50 focus:outline-none"
        >
          {GEOGRAPHIES.map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </select>
      </Field>

      <Field label="Fund size (US$M)">
        <input
          type="number"
          min={50}
          step={50}
          value={fundSize}
          onChange={(e) => setFundSize(Number(e.target.value))}
          className="w-28 rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink tabular-nums focus:border-accent/50 focus:outline-none"
        />
      </Field>

      <button
        type="submit"
        disabled={busy}
        className="h-[38px] rounded-lg bg-accent px-5 text-sm font-medium text-white transition hover:opacity-90 disabled:opacity-50"
      >
        {busy ? "Ranking…" : "Rank LPs"}
      </button>
    </form>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-2xs font-medium uppercase tracking-wide text-ink-faint">{label}</span>
      {children}
    </label>
  );
}
