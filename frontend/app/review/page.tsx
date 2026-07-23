import { PageHeader } from "@/components/layout/PageHeader";
import { ReviewList } from "@/components/review/ReviewList";

export default function ReviewPage() {
  return (
    <>
      <PageHeader
        title="Review queue"
        description="Low-confidence and contradictory extractions await human sign-off before entering the graph."
      />
      <ReviewList />
    </>
  );
}
