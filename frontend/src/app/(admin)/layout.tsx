import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { Topbar } from "@/components/layout/topbar";
import { SessionStatus } from "@/features/auth/session-status";
import { RoleGuard } from "@/features/auth/role-guard";
import { AdminMobileNav, AdminNav } from "@/features/admin/admin-nav";

export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell
      topbar={
        <Topbar>
          <AdminMobileNav />
          <SessionStatus />
        </Topbar>
      }
      sidebar={<AdminNav />}
    >
      <RoleGuard allow={["admin"]}>{children}</RoleGuard>
    </AppShell>
  );
}
