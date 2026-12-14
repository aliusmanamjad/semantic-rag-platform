import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { DocumentManager } from "@/features/documents/document-manager";

export const metadata: Metadata = { title: "Review documents — Semantic RAG Platform" };

export default function ReviewerDocumentsPage() {
  return (
    <>
      <PageHeader
        title="Documents"
        description="Read every knowledge base and document version, retry failed steps, or reprocess a version. Archive, restore and upload stay with administrators."
      />
      <DocumentManager mode="reviewer" />
    </>
  );
}
