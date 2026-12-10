import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { Topbar } from "@/components/layout/topbar";
import { WorkspaceMobileNav, WorkspaceNav } from "@/components/layout/workspace-nav";
import { SessionStatus } from "@/features/auth/session-status";

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell
      topbar={
        <Topbar>
          <WorkspaceMobileNav />
          <SessionStatus />
        </Topbar>
      }
      sidebar={<WorkspaceNav />}
    >
      {children}
    </AppShell>
  );
}
