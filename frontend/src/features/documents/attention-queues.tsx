"use client";

import { AlertTriangle, ScanText } from "lucide-react";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { adminErrorMessage } from "@/features/admin/errors";
import { useAttentionQueues } from "./use-attention-queues";

function QueueMessage({ children, error = false }: { children: string; error?: boolean }) {
  return (
    <p
      role={error ? "alert" : "status"}
      className={error ? "text-sm text-destructive" : "text-sm text-muted-foreground"}
    >
      {children}
    </p>
  );
}

export function AttentionQueues({ basePath = "/admin" }: { basePath?: string }) {
  const { ocr, failed } = useAttentionQueues();
  return (
    <section aria-labelledby="attention-heading" className="space-y-4">
      <div>
        <h2 id="attention-heading" className="text-lg font-semibold">
          Attention queues
        </h2>
        <p className="text-sm text-muted-foreground">
          Documents waiting on OCR or on a failed processing step.
        </p>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <ScanText className="size-4" aria-hidden="true" />
              OCR attention
              {ocr.data !== undefined && (
                <span className="ml-auto text-sm font-normal text-muted-foreground">
                  {ocr.data.total} total
                </span>
              )}
            </CardTitle>
            <CardDescription>Pages classified as OCR required or uncertain.</CardDescription>
          </CardHeader>
          <CardContent>
            {ocr.isPending ? (
              <QueueMessage>Loading OCR queue…</QueueMessage>
            ) : ocr.error !== null ? (
              <QueueMessage error>
                {adminErrorMessage(ocr.error, "load the OCR queue")}
              </QueueMessage>
            ) : ocr.data.items.length === 0 ? (
              <QueueMessage>No documents need OCR.</QueueMessage>
            ) : (
              <ul className="space-y-2">
                {ocr.data.items.map((item) => (
                  <li key={item.version_id}>
                    <Link
                      href={`${basePath}/documents/${item.document_id}`}
                      className="flex items-center justify-between gap-3 rounded-md border p-3 text-sm transition-colors hover:bg-muted"
                    >
                      <span className="min-w-0">
                        <span className="block truncate font-medium">{item.document_title}</span>
                        <span className="block truncate text-xs text-muted-foreground">
                          v{item.version_no} · pages {item.page_numbers.join(", ")} ·{" "}
                          {item.version_status}
                        </span>
                      </span>
                      <span className="shrink-0 font-semibold tabular-nums">{item.ocr_pages}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <AlertTriangle className="size-4" aria-hidden="true" />
              Failed jobs
              {failed.data !== undefined && (
                <span className="ml-auto text-sm font-normal text-muted-foreground">
                  {failed.data.total} total
                </span>
              )}
            </CardTitle>
            <CardDescription>Latest failed attempt per version and step.</CardDescription>
          </CardHeader>
          <CardContent>
            {failed.isPending ? (
              <QueueMessage>Loading failed jobs…</QueueMessage>
            ) : failed.error !== null ? (
              <QueueMessage error>
                {adminErrorMessage(failed.error, "load failed jobs")}
              </QueueMessage>
            ) : failed.data.items.length === 0 ? (
              <QueueMessage>No failed processing jobs.</QueueMessage>
            ) : (
              <ul className="space-y-2">
                {failed.data.items.map((item) => (
                  <li key={item.job_id}>
                    <Link
                      href={`${basePath}/documents/${item.document_id}`}
                      className="flex items-center justify-between gap-3 rounded-md border p-3 text-sm transition-colors hover:bg-muted"
                    >
                      <span className="min-w-0">
                        <span className="block truncate font-medium">{item.document_title}</span>
                        <span className="block truncate text-xs text-muted-foreground">
                          {item.step} · attempt {item.attempt} · v{item.version_no}
                        </span>
                      </span>
                      <span className="shrink-0 text-xs font-medium text-destructive">
                        {item.error_code ?? "FAILED"}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </section>
  );
}
