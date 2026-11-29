import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { Topbar } from "@/components/layout/topbar";
import { SessionStatus } from "@/features/auth/session-status";
import { AdminNav } from "@/features/admin/admin-nav";

export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell
      topbar={
        <Topbar>
          <SessionStatus />
        </Topbar>
      }
      sidebar={<AdminNav />}
    >
      {children}
    </AppShell>
  );
}
