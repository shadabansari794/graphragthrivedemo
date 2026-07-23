"use client";

import { useCallback, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import type { Citation, Subgraph } from "@/lib/types";
import { ChatInput } from "./ChatInput";
import { ChatMessage, MessageBubble } from "./MessageBubble";
import { EvidencePanel } from "./EvidencePanel";
import { ExampleQuestions } from "./ExampleQuestions";
import { Skeleton } from "@/components/common/Skeleton";

let counter = 0;
const nextId = () => `m${++counter}`;

/**
 * The /chat experience: conversation on the left, evidence (selected citation + subgraph) on the
 * right. Clicking a citation chip drives the evidence panel; clicking a subgraph node navigates to
 * that entity's history in the graph explorer.
 */
export function ChatPanel() {
  const router = useRouter();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [subgraph, setSubgraph] = useState<Subgraph | null>(null);
  const [citation, setCitation] = useState<Citation | null>(null);
  const [activeCitation, setActiveCitation] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    requestAnimationFrame(() => {
      scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
    });
  };

  const send = useCallback(async (text: string) => {
    const userMsg: ChatMessage = { id: nextId(), role: "user", text };
    const pendingId = nextId();
    setMessages((m) => [...m, userMsg, { id: pendingId, role: "assistant", text: "", pending: true }]);
    setBusy(true);
    scrollToBottom();
    try {
      const res = await api.query(text);
      setMessages((m) =>
        m.map((msg) =>
          msg.id === pendingId
            ? {
                id: pendingId,
                role: "assistant",
                text: res.answer,
                strategy: res.strategy_used,
                citations: res.citations,
              }
            : msg,
        ),
      );
      setSubgraph(res.subgraph);
      // auto-select first citation for immediate evidence
      if (res.citations[0]) {
        setCitation(res.citations[0]);
        setActiveCitation(`${pendingId}:0`);
      }
    } catch (err) {
      const message =
        err instanceof ApiError ? err.message : "Unexpected error contacting the agent.";
      setMessages((m) =>
        m.map((msg) =>
          msg.id === pendingId
            ? { id: pendingId, role: "assistant", text: `⚠️ ${message}` }
            : msg,
        ),
      );
    } finally {
      setBusy(false);
      scrollToBottom();
    }
  }, []);

  const onCitation = (msgId: string, idx: number, c: Citation) => {
    setCitation(c);
    setActiveCitation(`${msgId}:${idx}`);
  };

  const empty = messages.length === 0;

  return (
    <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[1fr_minmax(360px,42%)]">
      {/* conversation */}
      <div className="flex min-h-0 flex-col border-r border-line">
        <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto px-5 py-6">
          {empty ? (
            <ExampleQuestions onPick={send} />
          ) : (
            <div className="mx-auto flex max-w-2xl flex-col gap-5">
              {messages.map((msg) =>
                msg.pending ? (
                  <div key={msg.id} className="flex flex-col gap-2">
                    <Skeleton className="h-4 w-24" />
                    <div className="max-w-[92%] space-y-2 rounded-2xl rounded-bl-sm border border-line bg-surface-raised px-3.5 py-3">
                      <Skeleton className="h-3 w-full" />
                      <Skeleton className="h-3 w-[85%]" />
                      <Skeleton className="h-3 w-[70%]" />
                    </div>
                  </div>
                ) : (
                  <MessageBubble
                    key={msg.id}
                    message={msg}
                    activeCitation={activeCitation}
                    onCitation={(c) => {
                      const idx = msg.citations?.findIndex(
                        (x) => x.meeting_id === c.meeting_id && x.quote === c.quote,
                      );
                      onCitation(msg.id, idx ?? 0, c);
                    }}
                  />
                ),
              )}
            </div>
          )}
        </div>
        <ChatInput onSend={send} disabled={busy} />
      </div>

      {/* evidence */}
      <div className="hidden min-h-0 lg:block">
        <EvidencePanel
          subgraph={subgraph}
          citation={citation}
          onNodeClick={(n) => router.push(`/graph?entity=${encodeURIComponent(n.id)}`)}
        />
      </div>
    </div>
  );
}
