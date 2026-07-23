import { PageHeader } from "@/components/layout/PageHeader";
import { ChatPanel } from "@/components/chat/ChatPanel";

export default function ChatPage() {
  return (
    <>
      <PageHeader
        title="Ask the graph"
        description="Agentic GraphRAG with cited answers and an evidence subgraph."
      />
      <ChatPanel />
    </>
  );
}
