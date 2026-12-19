"use client";

import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Boxes,
  Copy,
  FileText,
  Layers,
  MessageSquare,
  MessagesSquare,
  ScanText,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ApiError } from "@/lib/api/client";
import { apiQueries } from "@/lib/api/queries";
import { cn } from "@/lib/utils";
import { adminErrorMessage } from "./errors";

interface AdminStats {
  documents_total: number;
  documents_indexed: number;
  ocr_required: number;
  duplicate_candidates: number;
  failed_jobs: number;
  chunks: number;
  embeddings: number;
  conversations_total: number;
  conversations_active: number;
  recent_activity?: Array<{
    id: string;
    action: string;
    target: string;
    created_at: string;
  }>;
}

interface StatItem {
  label: string;
  value: number;
  hint: string;
  icon: LucideIcon;
  href?: string;
  urgent?: boolean;
}

function statItems(stats: AdminStats, basePath: string): StatItem[] {
  return [
    {
      label: "Documents",
      value: stats.documents_total,
      hint: "Total in the library",
      icon: FileText,
      href: `${basePath}/documents`,
    },
    {
      label: "Indexed",
      value: stats.documents_indexed,
      hint: "Ready for retrieval",
      icon: ShieldCheck,
      href: `${basePath}/documents`,
    },
    {
      label: "OCR required",
      value: stats.ocr_required,
      hint: "Needs OCR processing",
      icon: ScanText,
      href: `${basePath}/documents`,
    },
    {
      label: "Duplicate candidates",
      value: stats.duplicate_candidates,
      hint: "Awaiting review",
      icon: Copy,
      href: `${basePath}/duplicates`,
    },
    {
      label: "Failed jobs",
      value: stats.failed_jobs,
      hint: "Need attention",
      icon: AlertTriangle,
      href: `${basePath}/documents`,
      urgent: stats.failed_jobs > 0,
    },
    {
      label: "Chunks",
      value: stats.chunks,
      hint: "Indexed text chunks",
      icon: Layers,
      href: `${basePath}/documents`,
    },
    {
      label: "Embeddings",
      value: stats.embeddings,
      hint: "Vectors in pgvector",
      icon: Boxes,
      href: `${basePath}/documents`,
    },
    {
      label: "Active chats",
      value: stats.conversations_active,
      hint: "Conversations with recent messages",
      icon: MessageSquare,
    },
    {
      label: "Total chats",
      value: stats.conversations_total,
      hint: "All chat conversations",
      icon: MessagesSquare,
    },
  ];
}

function Meter({
  label,
  value,
  total,
  hint,
}: {
  label: string;
  value: number;
  total: number;
  hint: string;
}) {
  const percent = total === 0 ? 0 : Math.min(100, Math.round((value / total) * 100));
  return (
    <div className="space-y-2">
      <div className="flex items-baseline justify-between gap-2">
        <p className="text-sm font-medium">{label}</p>
        <p className="text-xs tabular-nums text-muted-foreground">
          {value} / {total}
        </p>
      </div>
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={value}
        className="h-2 overflow-hidden rounded-full bg-muted"
      >
        <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
      </div>
      <p className="text-xs text-muted-foreground">{hint}</p>
    </div>
  );
}

export function AdminDashboard({ basePath = "/admin" }: { basePath?: string }) {
  const stats = useQuery({ ...apiQueries.adminStats(), refetchInterval: 30_000 });

  if (stats.isPending || stats.data === undefined) {
    return <LoadingState label="Loading stats…" />;
  }
  if (stats.error !== null) {
    return (
      <ErrorState
        title="Stats unavailable"
        description={adminErrorMessage(stats.error, "load admin stats")}
        requestId={stats.error instanceof ApiError ? stats.error.requestId : undefined}
      >
        <Button type="button" onClick={() => void stats.refetch()}>
          Retry
        </Button>
      </ErrorState>
    );
  }

  const data: AdminStats = stats.data;
  const activity = data.recent_activity ?? [];
  const attention = [
    data.failed_jobs > 0 && {
      label: "Failed processing jobs",
      count: data.failed_jobs,
      href: `${basePath}/documents`,
    },
    data.duplicate_candidates > 0 && {
      label: "Duplicates awaiting review",
      count: data.duplicate_candidates,
      href: `${basePath}/duplicates`,
    },
    data.ocr_required > 0 && {
      label: "Documents needing OCR",
      count: data.ocr_required,
      href: `${basePath}/documents`,
    },
  ].filter((item): item is { label: string; count: number; href: string } => Boolean(item));

  return (
    <div className="space-y-6">
      <section
        aria-labelledby="admin-stats-heading"
        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
      >
        <h2 id="admin-stats-heading" className="sr-only">
          Processing statistics
        </h2>
        {statItems(data, basePath).map((item) => {
          const card = (
            <Card className="h-full transition-colors group-hover:border-primary/50">
              <CardHeader className="gap-2">
                <div className="flex items-center justify-between gap-2">
                  <CardDescription>{item.label}</CardDescription>
                  <span
                    className={cn(
                      "flex size-9 items-center justify-center rounded-lg bg-accent text-accent-foreground",
                      item.urgent && "bg-destructive/10 text-destructive",
                    )}
                  >
                    <item.icon className="size-4" aria-hidden={true} />
                  </span>
                </div>
                <CardTitle className="text-3xl tabular-nums">{item.value}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">{item.hint}</CardContent>
            </Card>
          );
          return item.href === undefined ? (
            <div key={item.label} className="rounded-card">
              {card}
            </div>
          ) : (
            <Link key={item.label} href={item.href} className="group block rounded-card">
              {card}
            </Link>
          );
        })}
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Pipeline coverage</CardTitle>
            <CardDescription>How much of the library is ready for retrieval.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {data.documents_total === 0 ? (
              <EmptyState
                title="No documents yet"
                description="Upload a PDF in the documents section to start indexing."
              />
            ) : (
              <>
                <Meter
                  label="Indexed documents"
                  value={data.documents_indexed}
                  total={data.documents_total}
                  hint="A document is indexed only after its chunks and embeddings are complete."
                />
                <Meter
                  label="Embedded chunks"
                  value={data.embeddings}
                  total={data.chunks}
                  hint="Vectors stored in pgvector for the active embedding model."
                />
              </>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Needs attention</CardTitle>
            <CardDescription>Items the API reports as waiting or failing.</CardDescription>
          </CardHeader>
          <CardContent>
            {attention.length === 0 ? (
              <div className="flex items-center gap-3 rounded-md border border-dashed p-4 text-sm text-muted-foreground">
                <ShieldCheck className="size-5 text-success" aria-hidden="true" />
                Nothing needs attention right now.
              </div>
            ) : (
              <ul className="space-y-2">
                {attention.map((item) => (
                  <li key={item.label}>
                    <Link
                      href={item.href}
                      className="flex items-center justify-between gap-3 rounded-md border p-3 text-sm transition-colors hover:bg-muted"
                    >
                      <span className="flex items-center gap-2">
                        <AlertTriangle className="size-4 text-warning" aria-hidden="true" />
                        {item.label}
                      </span>
                      <span className="font-semibold tabular-nums">{item.count}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      <section aria-labelledby="recent-activity-heading">
        <div className="mb-3">
          <h2 id="recent-activity-heading" className="text-lg font-semibold">
            Recent activity
          </h2>
          <p className="text-sm text-muted-foreground">
            Latest recorded admin and processing actions.
          </p>
        </div>
        {activity.length === 0 ? (
          <EmptyState
            title="No activity yet"
            description="Actions will appear here once recorded."
          />
        ) : (
          <Card>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Action</TableHead>
                  <TableHead>Target</TableHead>
                  <TableHead>When</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {activity.map((entry) => (
                  <TableRow key={entry.id}>
                    <TableCell className="font-medium">{entry.action}</TableCell>
                    <TableCell className="max-w-72 truncate">{entry.target}</TableCell>
                    <TableCell className="whitespace-nowrap text-muted-foreground">
                      {new Date(entry.created_at).toLocaleString()}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        )}
      </section>
    </div>
  );
}
