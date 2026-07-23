import type { ReactNode } from "react";

type Tone = "neutral" | "accent" | "valid" | "warn" | "danger";

const TONES: Record<Tone, string> = {
  neutral: "border-line bg-surface-sunken text-ink-muted",
  accent: "border-accent/30 bg-accent/10 text-accent",
  valid: "border-valid/30 bg-valid/10 text-valid",
  warn: "border-warn/30 bg-warn/10 text-warn",
  danger: "border-danger/30 bg-danger/10 text-danger",
};

export function Badge({
  children,
  tone = "neutral",
  className = "",
}: {
  children: ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-2xs font-medium ${TONES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
