import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { AdminDashboard } from "@/features/admin/admin-dashboard";

export const metadata: Metadata = { title: "Admin — Semantic RAG Platform" };

export default function AdminPage() {
  return (
    <>
      <PageHeader
        title="Admin overview"
        description="Processing totals and recent activity reported by the API."
      />
      <AdminDashboard />
    </>
  );
}
