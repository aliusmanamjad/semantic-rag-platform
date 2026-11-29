import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { Topbar } from "@/components/layout/topbar";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell topbar={<Topbar />}>
      <div className="mx-auto w-full max-w-md">{children}</div>
    </AppShell>
  );
}
