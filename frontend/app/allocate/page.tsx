import { PageHeader } from "@/components/layout/PageHeader";
import { AllocatePanel } from "@/components/allocate/AllocatePanel";

export default function AllocatePage() {
  return (
    <>
      <PageHeader
        title="Allocation intelligence"
        description="Rank LPs for a fund by appetite match, historical pattern, and relationship warmth."
      />
      <AllocatePanel />
    </>
  );
}
