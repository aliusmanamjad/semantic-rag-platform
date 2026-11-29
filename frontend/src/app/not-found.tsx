import Link from "next/link";
import { AppShell } from "@/components/layout/app-shell";
import { EmptyState } from "@/components/layout/states";
import { Topbar } from "@/components/layout/topbar";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <AppShell topbar={<Topbar />}>
      <EmptyState
        title="Page not found"
        description="The page you requested does not exist or is no longer available."
      >
        <Button asChild>
          <Link href="/">Return home</Link>
        </Button>
      </EmptyState>
    </AppShell>
  );
}
