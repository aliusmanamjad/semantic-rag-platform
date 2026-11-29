import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { Topbar } from "@/components/layout/topbar";

export default function PublicLayout({ children }: { children: ReactNode }) {
  return <AppShell topbar={<Topbar />}>{children}</AppShell>;
}
