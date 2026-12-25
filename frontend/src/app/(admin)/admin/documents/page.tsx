import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { DocumentManager } from "@/features/documents/document-manager";

export const metadata: Metadata = { title: "Documents — Semantic RAG Platform" };

interface DocumentsPageProps {
  searchParams: Promise<{ kb_id?: string | string[] }>;
}

export default async function DocumentsPage({ searchParams }: DocumentsPageProps) {
  const params = await searchParams;
  const kbParam = Array.isArray(params.kb_id) ? params.kb_id[0] : params.kb_id;
  const initialKbId = kbParam?.trim() || undefined;
  return (
    <>
      <PageHeader
        title="Documents"
        description="Upload PDFs, or pull the captured LDA website corpus, and track every version through automatic processing. Status comes from the API."
      />
      <DocumentManager key={initialKbId ?? "all"} initialKbId={initialKbId} />
    </>
  );
}
