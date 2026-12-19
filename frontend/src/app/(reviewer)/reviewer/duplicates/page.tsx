import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { DuplicateManager } from "@/features/duplicates/duplicate-manager";

export const metadata: Metadata = { title: "Review duplicates — Semantic RAG Platform" };

export default function ReviewerDuplicatesPage() {
  return (
    <>
      <PageHeader
        title="Duplicate review"
        description="Approve or reject candidate matches reported by the API. Decisions are append-only and audited."
      />
      <DuplicateManager basePath="/reviewer" />
    </>
  );
}
