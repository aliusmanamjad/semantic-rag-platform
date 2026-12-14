import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { Topbar } from "@/components/layout/topbar";
import { RoleGuard } from "@/features/auth/role-guard";
import { SessionStatus } from "@/features/auth/session-status";
import { ReviewerMobileNav, ReviewerNav } from "@/features/reviewer/reviewer-nav";

export default function ReviewerLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell
      topbar={
        <Topbar>
          <ReviewerMobileNav />
          <SessionStatus />
        </Topbar>
      }
      sidebar={<ReviewerNav />}
    >
      <RoleGuard allow={["reviewer", "admin"]}>{children}</RoleGuard>
    </AppShell>
  );
}
