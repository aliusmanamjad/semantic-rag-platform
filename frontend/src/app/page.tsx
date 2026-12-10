import { BookOpen, LayoutDashboard, MessageSquare, MessageSquareText } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { PageHeader } from "@/components/layout/page-header";
import { Sidebar, type SidebarItem } from "@/components/layout/sidebar";
import { Topbar } from "@/components/layout/topbar";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SessionStatus } from "@/features/auth/session-status";
import { publicChatEnabled, registrationEnabled } from "@/lib/config";

export default function Home() {
  const items: SidebarItem[] = [
    { href: "/", label: "Overview", icon: <BookOpen className="size-4" aria-hidden="true" /> },
    {
      href: "/dashboard",
      label: "Dashboard",
      icon: <LayoutDashboard className="size-4" aria-hidden="true" />,
    },
    {
      href: "/chat",
      label: "Chat",
      icon: <MessageSquare className="size-4" aria-hidden="true" />,
    },
  ];
  if (publicChatEnabled) {
    items.push({
      href: "/public/chat",
      label: "Public chat",
      icon: <MessageSquareText className="size-4" aria-hidden="true" />,
    });
  }
  if (!registrationEnabled) items.push({ href: "/login", label: "Sign in" });

  return (
    <AppShell
      topbar={
        <Topbar>
          <SessionStatus />
        </Topbar>
      }
      sidebar={<Sidebar sections={[{ items }]} activeHref="/" />}
    >
      <PageHeader
        title="Semantic RAG Platform"
        description="Grounded, cited answers from your PDF knowledge bases."
      />
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle>Foundation ready</CardTitle>
              <Badge variant="success">F0–F4</Badge>
            </div>
            <CardDescription>
              Design tokens, auth, and grounded chat with citations are in place.
            </CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            Open the dashboard or chat to use the user workspace.
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Contract-first UI</CardTitle>
            <CardDescription>
              All data access goes through the generated API client.
            </CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            Dev-only contract fixtures are available when mock mode is explicitly enabled.
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
