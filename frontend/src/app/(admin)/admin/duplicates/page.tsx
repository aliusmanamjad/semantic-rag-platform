import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { DuplicateManager } from "@/features/duplicates/duplicate-manager";

export const metadata: Metadata = { title: "Duplicates — Semantic RAG Platform" };

export default function DuplicatesPage() {
  return (
    <>
      <PageHeader
        title="Duplicate review"
        description="Approve or reject candidate matches reported by the API."
      />
      <DuplicateManager />
    </>
  );
}
