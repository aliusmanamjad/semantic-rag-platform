import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { DocumentDetailView } from "@/features/documents/document-detail-view";

export const metadata: Metadata = { title: "Review document — Semantic RAG Platform" };

export default async function ReviewerDocumentDetailPage({
  params,
}: {
  params: Promise<{ doc_id: string }>;
}) {
  const { doc_id: documentId } = await params;
  return (
    <>
      <PageHeader
        title="Document review"
        description="Versions, processing jobs and page extraction results. Retry and reprocess are available; archive and restore are not."
        actions={
          <Button asChild variant="outline">
            <Link href="/reviewer/documents">Back to documents</Link>
          </Button>
        }
      />
      <DocumentDetailView documentId={documentId} canManageArchive={false} />
    </>
  );
}
