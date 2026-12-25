import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { DocumentManager } from "@/features/documents/document-manager";

export const metadata: Metadata = { title: "Review documents — Semantic RAG Platform" };

interface ReviewerDocumentsPageProps {
  searchParams: Promise<{ kb_id?: string | string[] }>;
}

export default async function ReviewerDocumentsPage({ searchParams }: ReviewerDocumentsPageProps) {
  const params = await searchParams;
  const kbParam = Array.isArray(params.kb_id) ? params.kb_id[0] : params.kb_id;
  const initialKbId = kbParam?.trim() || undefined;
  return (
    <>
      <PageHeader
        title="Documents"
        description="Read every knowledge base and document version, retry failed steps, or reprocess a version. Archive, restore and upload stay with administrators."
      />
      <DocumentManager key={initialKbId ?? "all"} mode="reviewer" initialKbId={initialKbId} />
    </>
  );
}
