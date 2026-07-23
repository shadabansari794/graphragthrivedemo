import { Suspense } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { GraphExplorer } from "@/components/graph/GraphExplorer";

export default function GraphPage() {
  return (
    <>
      <PageHeader
        title="Graph explorer"
        description="Scrub the 12-month timeline and watch facts open and close. Click a node for its history."
      />
      <Suspense fallback={<div className="flex-1" />}>
        <GraphExplorer />
      </Suspense>
    </>
  );
}
