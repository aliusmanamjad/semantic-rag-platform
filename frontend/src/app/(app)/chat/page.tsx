import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { AdminChatPanel } from "@/features/chat-review/admin-chat-panel";

export const metadata: Metadata = { title: "Chat Dashboard — Semantic RAG Platform" };

export default function ChatPage() {
  return (
    <>
      <PageHeader
        title="Chat Dashboard"
        description="Chat volume, answer quality signals and every conversation across users and public sessions."
      />
      <AdminChatPanel />
    </>
  );
}
