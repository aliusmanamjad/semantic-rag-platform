import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { PageHeader } from "@/components/layout/page-header";
import { PublicChatView } from "@/features/chat/public-chat-view";
import { publicChatEnabled } from "@/lib/config";

export const metadata: Metadata = { title: "Public chat — Semantic RAG Platform" };

export default function PublicChatPage() {
  if (!publicChatEnabled) notFound();

  return (
    <>
      <PageHeader
        title="Public chat"
        description="Grounded answers from public knowledge bases only."
      />
      <PublicChatView />
    </>
  );
}
