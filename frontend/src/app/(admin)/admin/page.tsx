import { FileText, MessageSquare, Users } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { AdminDashboard } from "@/features/admin/admin-dashboard";

export const metadata: Metadata = { title: "Admin — Semantic RAG Platform" };

export default function AdminPage() {
  return (
    <>
      <PageHeader
        title="Admin overview"
        description="Processing totals and recent activity reported by the API."
        actions={
          <>
            <Button variant="outline" size="sm" asChild>
              <Link href="/admin/documents">
                <FileText className="size-4" aria-hidden="true" />
                Documents
              </Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link href="/admin/users">
                <Users className="size-4" aria-hidden="true" />
                Users
              </Link>
            </Button>
            <Button size="sm" asChild>
              <Link href="/chat">
                <MessageSquare className="size-4" aria-hidden="true" />
                Open chat
              </Link>
            </Button>
          </>
        }
      />
      <AdminDashboard />
    </>
  );
}
