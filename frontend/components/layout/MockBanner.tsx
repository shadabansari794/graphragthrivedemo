"use client";

import { useEffect, useState } from "react";
import { onMockModeChange } from "@/lib/api";

/** Thin, honest banner shown when the client is serving mock data because the backend is down. */
export function MockBanner() {
  const [usingMock, setUsingMock] = useState(false);
  useEffect(() => onMockModeChange(setUsingMock), []);

  if (!usingMock) return null;
  return (
    <div className="flex items-center justify-center gap-2 border-b border-warn/20 bg-warn/10 px-4 py-1.5 text-2xs font-medium text-warn">
      <span className="inline-block h-1.5 w-1.5 rounded-full bg-warn" />
      Demo data — backend not reachable. Showing mock responses from the synthetic universe.
    </div>
  );
}
