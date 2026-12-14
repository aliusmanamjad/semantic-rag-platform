import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { PublicFooter } from "@/features/public-portal/public-footer";
import { PublicHeader } from "@/features/public-portal/public-header";
import { publicChatEnabled } from "@/lib/config";

export default function PublicLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell topbar={<PublicHeader chatEnabled={publicChatEnabled} />} footer={<PublicFooter />}>
      {children}
    </AppShell>
  );
}
