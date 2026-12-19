"use client";

import { EmptyState, LoadingState } from "@/components/layout/states";
import { useSession } from "@/hooks/use-session";
import { ChatDashboard } from "./chat-dashboard";

/** Chat dashboard, restricted to administrators. */
export function AdminChatPanel() {
  const { user, isPending } = useSession();
  if (isPending) return <LoadingState label="Checking access…" />;
  if (user?.role !== "admin") {
    return (
      <EmptyState
        title="Administrators only"
        description="The chat dashboard is available to administrator accounts."
      />
    );
  }
  return <ChatDashboard />;
}
