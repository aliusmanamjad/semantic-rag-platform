"use client";

import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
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
import { adminErrorMessage } from "./errors";

function statItems(stats: {
  documents_total: number;
  documents_indexed: number;
  ocr_required: number;
  duplicate_candidates: number;
  failed_jobs: number;
  chunks: number;
  embeddings: number;
}): Array<{ label: string; value: number; hint: string }> {
  return [
    { label: "Documents", value: stats.documents_total, hint: "Total in the library" },
    { label: "Indexed", value: stats.documents_indexed, hint: "Ready for retrieval" },
    { label: "OCR required", value: stats.ocr_required, hint: "Needs OCR processing" },
    { label: "Duplicate candidates", value: stats.duplicate_candidates, hint: "Awaiting review" },
    { label: "Failed jobs", value: stats.failed_jobs, hint: "Need attention" },
    { label: "Chunks", value: stats.chunks, hint: "Indexed text chunks" },
    { label: "Embeddings", value: stats.embeddings, hint: "Vectors in pgvector" },
  ];
}

export function AdminDashboard() {
  const stats = useQuery({ ...apiQueries.adminStats(), refetchInterval: 30_000 });

  if (stats.isPending || stats.data === undefined) {
    return <LoadingState label="Loading admin stats…" />;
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

  const activity = stats.data.recent_activity ?? [];
  return (
    <div className="space-y-6">
      <section
        aria-labelledby="admin-stats-heading"
        className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
      >
        <h2 id="admin-stats-heading" className="sr-only">
          Processing statistics
        </h2>
        {statItems(stats.data).map((item) => (
          <Card key={item.label}>
            <CardHeader className="gap-1">
              <CardDescription>{item.label}</CardDescription>
              <CardTitle className="text-3xl tabular-nums">{item.value}</CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">{item.hint}</CardContent>
          </Card>
        ))}
      </section>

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
                    <TableCell className="text-muted-foreground">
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
