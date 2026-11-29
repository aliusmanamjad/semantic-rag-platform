import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { DocumentDetailView } from "@/features/documents/document-detail-view";

export const metadata: Metadata = { title: "Document detail — Semantic RAG Platform" };

export default async function DocumentDetailPage({
  params,
}: {
  params: Promise<{ doc_id: string }>;
}) {
  const { doc_id: documentId } = await params;
  return (
    <>
      <PageHeader
        title="Document detail"
        description="Versions, processing jobs, and page-level extraction results."
        actions={
          <Button asChild variant="outline">
            <Link href="/admin/documents">Back to documents</Link>
          </Button>
        }
      />
      <DocumentDetailView documentId={documentId} />
    </>
  );
}
