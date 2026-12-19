"use client";

import Link from "next/link";
import { FileDown, Globe2, Layers, RefreshCw } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { KnowledgeBase } from "@/lib/api/types";
import { documentStatusLabel, documentStatusVariant, type DocumentStatus } from "./status";
import { useWebCaptures } from "./use-web-captures";

function formatBytes(value: number | null | undefined): string {
  if (value === null || value === undefined || value <= 0) return "unknown size";
  if (value < 1024 * 1024) return `${Math.max(1, Math.round(value / 1024))} KB`;
  return `${(value / (1024 * 1024)).toFixed(1)} MB`;
}

function CaptureStatus({ status }: { status: DocumentStatus | null | undefined }) {
  if (status === null || status === undefined) {
    return <Badge variant="outline">Not in library</Badge>;
  }
  return <Badge variant={documentStatusVariant(status)}>{documentStatusLabel(status)}</Badge>;
}

export function WebCaptureCard({
  knowledgeBases,
  readOnly = false,
  documentBasePath = "/admin",
}: {
  knowledgeBases: KnowledgeBase[];
  readOnly?: boolean;
  documentBasePath?: string;
}) {
  const captures = useWebCaptures();
  const [kbId, setKbId] = useState(knowledgeBases[0]?.id ?? "");
  const summary = captures.summary;
  const indexedCount =
    summary?.documents.filter((item) => item.document_status === "INDEXED").length ?? 0;

  const queue = async () => {
    if (kbId === "") return;
    try {
      await captures.ingest(kbId);
    } catch {
      // The hook exposes the message; the card renders it below.
    }
  };

  return (
    <Card>
      <CardHeader className="gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <CardTitle className="flex items-center gap-2 text-base">
            <Globe2 className="size-4 text-primary" aria-hidden="true" />
            Website corpus
          </CardTitle>
          <CardDescription>
            Captured pages and downloaded files become separate documents and are processed
            automatically through the same pipeline as uploads. Near-duplicates stop in duplicate
            review rather than being overwritten.
            {readOnly ? " Adding the corpus to a knowledge base stays with administrators." : ""}
          </CardDescription>
        </div>
        <Button
          type="button"
          size="sm"
          variant="outline"
          onClick={() => void captures.refresh()}
          disabled={captures.isLoading}
        >
          <RefreshCw className="size-4" aria-hidden="true" />
          Reload
        </Button>
      </CardHeader>
      <CardContent className="space-y-4">
        {captures.error !== null ? (
          <p
            role="alert"
            className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
          >
            {captures.error}
          </p>
        ) : captures.isLoading || summary === undefined ? (
          <p role="status" className="text-sm text-muted-foreground">
            Reading the capture manifest…
          </p>
        ) : !summary.available ? (
          <div className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">
            <p className="font-medium text-foreground">No website capture found</p>
            <p className="mt-1">
              Run{" "}
              <code className="rounded bg-muted px-1 py-0.5 text-xs">
                python -m app.cli crawl-website --url https://lda.gop.pk
              </code>{" "}
              in the backend, then reload this page.
            </p>
          </div>
        ) : (
          <>
            <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
              <div className="rounded-md border p-3">
                <dt className="text-xs text-muted-foreground">Source</dt>
                <dd className="truncate font-medium" title={summary.base ?? undefined}>
                  {summary.base ?? "Unknown"}
                </dd>
              </div>
              <div className="rounded-md border p-3">
                <dt className="text-xs text-muted-foreground">Pages</dt>
                <dd className="font-medium tabular-nums">{summary.page_count}</dd>
              </div>
              <div className="rounded-md border p-3">
                <dt className="text-xs text-muted-foreground">Files</dt>
                <dd className="font-medium tabular-nums">{summary.document_count}</dd>
              </div>
              <div className="rounded-md border p-3">
                <dt className="text-xs text-muted-foreground">Captured</dt>
                <dd className="font-medium">
                  {summary.fetched_at ? new Date(summary.fetched_at).toLocaleDateString() : "—"}
                </dd>
              </div>
            </dl>

            {!readOnly && (
              <>
                <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
                  <div className="space-y-2">
                    <Label htmlFor="web-capture-kb">Add to knowledge base</Label>
                    <Select value={kbId} onValueChange={setKbId}>
                      <SelectTrigger id="web-capture-kb">
                        <SelectValue placeholder="Choose a knowledge base" />
                      </SelectTrigger>
                      <SelectContent>
                        {knowledgeBases.map((item) => (
                          <SelectItem key={item.id} value={item.id}>
                            {item.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <Button
                    type="button"
                    onClick={() => void queue()}
                    disabled={kbId === "" || captures.ingesting}
                  >
                    <Layers className="size-4" aria-hidden="true" />
                    {captures.ingesting ? "Queueing…" : "Add corpus to library"}
                  </Button>
                </div>

                <div role="status" aria-live="polite" className="space-y-1 text-sm">
                  {captures.ingestError !== null && (
                    <p className="rounded-md border border-destructive px-3 py-2 text-destructive">
                      {captures.ingestError}
                    </p>
                  )}
                  {captures.lastResult !== undefined && (
                    <p className="rounded-md border px-3 py-2">
                      Queued {captures.lastResult.pages_queued} page(s) and{" "}
                      {captures.lastResult.documents_queued} file(s); {captures.lastResult.skipped}{" "}
                      already in the library.
                    </p>
                  )}
                </div>
              </>
            )}

            {summary.documents.length > 0 ? (
              <div className="space-y-2">
                <p className="flex items-center gap-2 text-sm font-medium">
                  <FileDown className="size-4 text-muted-foreground" aria-hidden="true" />
                  Captured files
                  <Badge variant="secondary">{summary.documents.length}</Badge>
                  <span className="text-xs font-normal text-muted-foreground">
                    {indexedCount} indexed
                  </span>
                </p>
                <ul className="max-h-56 divide-y overflow-auto rounded-md border text-sm">
                  {summary.documents.map((item) => (
                    <li
                      key={item.document_id ?? `${item.filename}-${item.heading}`}
                      className="flex items-center justify-between gap-3 px-3 py-2"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium" title={item.heading}>
                          {item.heading || item.filename}
                        </p>
                        <p className="truncate text-xs text-muted-foreground" title={item.filename}>
                          {item.filename}
                        </p>
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <span className="text-xs text-muted-foreground">
                          {formatBytes(item.bytes)}
                        </span>
                        {item.document_id ? (
                          <Link
                            href={`${documentBasePath}/documents/${item.document_id}`}
                            aria-label={`Open ${item.filename}`}
                          >
                            <CaptureStatus status={item.document_status} />
                          </Link>
                        ) : (
                          <CaptureStatus status={item.document_status} />
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">
                The capture contains pages but no downloadable files.
              </p>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
