import { Copy, FileText } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { AdminDashboard } from "@/features/admin/admin-dashboard";
import { AttentionQueues } from "@/features/documents/attention-queues";

export const metadata: Metadata = { title: "Review — Semantic RAG Platform" };

export default function ReviewerOverviewPage() {
  return (
    <>
      <PageHeader
        title="Review overview"
        description="Processing totals and recent activity across the knowledge library."
        actions={
          <>
            <Button variant="outline" size="sm" asChild>
              <Link href="/reviewer/documents">
                <FileText className="size-4" aria-hidden="true" />
                Documents
              </Link>
            </Button>
            <Button size="sm" asChild>
              <Link href="/reviewer/duplicates">
                <Copy className="size-4" aria-hidden="true" />
                Duplicates
              </Link>
            </Button>
          </>
        }
      />
      <AdminDashboard basePath="/reviewer" />
      <div className="mt-6">
        <AttentionQueues basePath="/reviewer" />
      </div>
    </>
  );
}
