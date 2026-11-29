import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { publicChatEnabled } from "@/lib/config";

export const metadata: Metadata = { title: "Dashboard — Semantic RAG Platform" };

export default function DashboardPage() {
  return (
    <>
      <PageHeader title="Dashboard" description="Your workspace for grounded, cited answers." />
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Workspace chat</CardTitle>
            <CardDescription>
              Ask questions across the knowledge bases you are allowed to access.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild>
              <Link href="/chat">Open chat</Link>
            </Button>
          </CardContent>
        </Card>
        {publicChatEnabled && (
          <Card>
            <CardHeader>
              <CardTitle>Public chat</CardTitle>
              <CardDescription>
                A session-scoped chat limited to public knowledge bases.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Button variant="outline" asChild>
                <Link href="/public/chat">Open public chat</Link>
              </Button>
            </CardContent>
          </Card>
        )}
      </div>
    </>
  );
}
