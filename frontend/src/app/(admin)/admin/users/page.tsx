import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { UserManager } from "@/features/users/user-manager";

export const metadata: Metadata = { title: "Users — Semantic RAG Platform" };

export default function UsersPage() {
  return (
    <>
      <PageHeader
        title="Users"
        description="Review accounts, change roles and deactivate access. Changes come from the API and are audited."
      />
      <UserManager />
    </>
  );
}
