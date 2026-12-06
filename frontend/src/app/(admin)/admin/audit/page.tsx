import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { AuditLogView } from "@/features/audit/audit-log-view";

export const metadata: Metadata = { title: "Audit log — Semantic RAG Platform" };

export default function AuditPage() {
  return (
    <>
      <PageHeader
        title="Audit log"
        description="Administrative actions recorded by the API. Filter by action or target type."
      />
      <AuditLogView />
    </>
  );
}
