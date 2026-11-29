import type { Metadata } from "next";
import { Suspense } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { LoadingState } from "@/components/layout/states";
import { ChatView } from "@/features/chat/chat-view";

export const metadata: Metadata = { title: "Chat — Semantic RAG Platform" };

export default function ChatPage() {
  return (
    <>
      <PageHeader
        title="Chat"
        description="Answers are grounded in retrieved documents and show their sources."
      />
      <Suspense fallback={<LoadingState label="Preparing chat…" />}>
        <ChatView />
      </Suspense>
    </>
  );
}
