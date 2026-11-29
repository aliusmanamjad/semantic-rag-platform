import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { KnowledgeBaseManager } from "@/features/knowledge-bases/knowledge-base-manager";

export const metadata: Metadata = { title: "Knowledge bases — Semantic RAG Platform" };

export default function KnowledgeBasesPage() {
  return (
    <>
      <PageHeader
        title="Knowledge bases"
        description="Create collections and control which users can retrieve from them."
      />
      <KnowledgeBaseManager />
    </>
  );
}
