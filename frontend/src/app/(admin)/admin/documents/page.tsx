import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { DocumentManager } from "@/features/documents/document-manager";

export const metadata: Metadata = { title: "Documents — Semantic RAG Platform" };

export default function DocumentsPage() {
  return (
    <>
      <PageHeader
        title="Documents"
        description="Upload PDFs, or pull the captured LDA website corpus, and track every version through automatic processing. Status comes from the API."
      />
      <DocumentManager />
    </>
  );
}
