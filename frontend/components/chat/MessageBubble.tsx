"use client";

import { Fragment } from "react";
import { CitationChip } from "./CitationChip";
import { StrategyBadge } from "./StrategyBadge";
import type { Citation, QueryStrategy } from "@/lib/types";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  strategy?: QueryStrategy;
  citations?: Citation[];
  pending?: boolean;
}

/** Minimal inline **bold** renderer (answers use it for emphasis on the operative fact). */
function renderText(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((p, i) =>
    p.startsWith("**") && p.endsWith("**") ? (
      <strong key={i} className="font-semibold text-ink">
        {p.slice(2, -2)}
      </strong>
    ) : (
      <Fragment key={i}>{p}</Fragment>
    ),
  );
}

export function MessageBubble({
  message,
  activeCitation,
  onCitation,
}: {
  message: ChatMessage;
  activeCitation?: string | null;
  onCitation?: (citation: Citation) => void;
}) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-accent/15 px-3.5 py-2 text-sm text-ink">
          {message.text}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {message.strategy && (
        <div>
          <StrategyBadge strategy={message.strategy} />
        </div>
      )}
      <div className="max-w-[92%] rounded-2xl rounded-bl-sm border border-line bg-surface-raised px-3.5 py-2.5 text-sm leading-relaxed text-ink-muted">
        {renderText(message.text)}
      </div>
      {message.citations && message.citations.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 pl-1">
          <span className="text-2xs text-ink-faint">Sources</span>
          {message.citations.map((c, i) => (
            <CitationChip
              key={`${c.meeting_id}-${i}`}
              citation={c}
              index={i + 1}
              active={activeCitation === `${message.id}:${i}`}
              onClick={() => onCitation?.(c)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
