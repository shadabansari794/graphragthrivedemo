"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

interface NavItem {
  href: string;
  label: string;
  hint: string;
  icon: ReactNode;
}

const NAV: NavItem[] = [
  {
    href: "/chat",
    label: "Ask the graph",
    hint: "Agentic GraphRAG Q&A",
    icon: (
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
    ),
  },
  {
    href: "/graph",
    label: "Graph explorer",
    hint: "Scrub time, watch facts evolve",
    icon: (
      <>
        <circle cx="5" cy="6" r="2" />
        <circle cx="19" cy="6" r="2" />
        <circle cx="12" cy="18" r="2" />
        <path d="M6.7 7.3 10.5 16M17.3 7.3 13.5 16M7 6h10" />
      </>
    ),
  },
  {
    href: "/review",
    label: "Review queue",
    hint: "Human-in-the-loop",
    icon: (
      <>
        <path d="M9 11l3 3L22 4" />
        <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
      </>
    ),
  },
  {
    href: "/allocate",
    label: "Allocation",
    hint: "Rank LPs for a fund",
    icon: (
      <>
        <line x1="12" y1="20" x2="12" y2="10" />
        <line x1="18" y1="20" x2="18" y2="4" />
        <line x1="6" y1="20" x2="6" y2="16" />
      </>
    ),
  },
];

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="flex w-60 shrink-0 flex-col border-r border-line bg-surface-raised">
      <div className="flex items-center gap-2.5 px-5 py-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/15 text-accent">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 7v5l3 2" />
          </svg>
        </div>
        <div className="leading-tight">
          <div className="text-sm font-semibold tracking-tight text-ink">TemporalMind</div>
          <div className="text-2xs text-ink-faint">Temporal GraphRAG</div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-2">
        {NAV.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`group flex items-start gap-3 rounded-lg px-3 py-2 transition ${
                active
                  ? "bg-accent/10 text-ink"
                  : "text-ink-muted hover:bg-surface-sunken hover:text-ink"
              }`}
            >
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
                className={`mt-0.5 shrink-0 ${active ? "text-accent" : "text-ink-faint group-hover:text-ink-muted"}`}
              >
                {item.icon}
              </svg>
              <span className="leading-tight">
                <span className="block text-sm font-medium">{item.label}</span>
                <span className="block text-2xs text-ink-faint">{item.hint}</span>
              </span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-line px-5 py-4">
        <p className="text-2xs leading-relaxed text-ink-faint">
          Bi-temporal knowledge graph over LP/GP meeting transcripts. Every answer cites its source
          meetings.
        </p>
      </div>
    </aside>
  );
}
