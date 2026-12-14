import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { AuditLogView } from "@/features/audit/audit-log-view";

export const metadata: Metadata = { title: "Review audit log — Semantic RAG Platform" };

export default function ReviewerAuditPage() {
  return (
    <>
      <PageHeader
        title="Audit log"
        description="Actions recorded by the API. Filter by action or target type."
      />
      <AuditLogView />
    </>
  );
}
