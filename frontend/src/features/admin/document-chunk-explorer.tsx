"use client";

import { FileText } from "lucide-react";
import { useState } from "react";
import { Pagination } from "@/components/layout/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { documentStatusLabel, documentStatusVariant } from "@/features/documents/status";
import { useDocuments } from "@/features/documents/use-documents";
import { cn } from "@/lib/utils";
import { useDocumentChunks } from "./use-document-chunks";

const DOCUMENT_LIMIT = 10;
const CHUNK_LIMIT = 10;

export function DocumentChunkExplorer() {
  const [documentOffset, setDocumentOffset] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [chunkOffset, setChunkOffset] = useState(0);
  const documents = useDocuments({ limit: DOCUMENT_LIMIT, offset: documentOffset });
  const chunks = useDocumentChunks(selectedId, chunkOffset, CHUNK_LIMIT);
  const selected = documents.items.find((item) => item.id === selectedId);

  const select = (id: string) => {
    setSelectedId(id === selectedId ? null : id);
    setChunkOffset(0);
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <div className="flex flex-col gap-1">
          <CardTitle>Documents and chunks</CardTitle>
          <CardDescription className="text-xs">
            Pick a document to inspect the chunks stored for its published (or newest) version.
          </CardDescription>
        </div>
        <FileText className="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
      </CardHeader>
      <CardContent className="grid gap-4 pt-4 lg:grid-cols-2">
        <section className="space-y-2" aria-label="Documents">
          <p className="text-sm font-medium">Documents</p>
          {documents.isLoading ? (
            <p role="status" className="text-sm text-muted-foreground">
              Loading documents…
            </p>
          ) : documents.error !== null ? (
            <div className="space-y-2">
              <p role="alert" className="text-sm text-destructive">
                {documents.error}
              </p>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => void documents.refresh()}
              >
                Retry
              </Button>
            </div>
          ) : documents.items.length === 0 ? (
            <p className="text-sm text-muted-foreground">No documents are available.</p>
          ) : (
            <>
              <ul className="max-h-80 divide-y overflow-auto rounded-md border">
                {documents.items.map((item) => (
                  <li key={item.id}>
                    <button
                      type="button"
                      aria-pressed={item.id === selectedId}
                      onClick={() => select(item.id)}
                      className={cn(
                        "flex w-full items-center justify-between gap-3 px-3 py-2 text-left text-sm hover:bg-muted/60",
                        item.id === selectedId && "bg-muted",
                      )}
                    >
                      <span className="min-w-0">
                        <span className="block truncate font-medium">{item.title}</span>
                        <span className="block truncate text-xs text-muted-foreground">
                          {item.filename}
                        </span>
                      </span>
                      <Badge variant={documentStatusVariant(item.status)}>
                        {documentStatusLabel(item.status)}
                      </Badge>
                    </button>
                  </li>
                ))}
              </ul>
              <Pagination
                total={documents.total}
                offset={documents.offset}
                limit={documents.limit}
                noun="document"
                onOffsetChange={setDocumentOffset}
              />
            </>
          )}
        </section>

        <section className="space-y-2" aria-label="Chunks">
          <p className="flex items-center gap-2 text-sm font-medium">
            Chunks
            {selectedId !== null && chunks.page !== undefined && (
              <Badge variant="secondary">{chunks.page.total}</Badge>
            )}
          </p>
          {selectedId === null ? (
            <p className="text-sm text-muted-foreground">
              Select a document on the left to see its chunks.
            </p>
          ) : chunks.error !== null ? (
            <div className="space-y-2">
              <p role="alert" className="text-sm text-destructive">
                {chunks.error}
              </p>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => void chunks.refresh()}
              >
                Retry
              </Button>
            </div>
          ) : chunks.isLoading || chunks.page === undefined ? (
            <p role="status" className="text-sm text-muted-foreground">
              Loading chunks…
            </p>
          ) : chunks.page.items.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              {selected?.title ?? "This document"} has no chunks stored yet - it may not have been
              chunked or indexed.
            </p>
          ) : (
            <>
              {chunks.page.summary !== undefined && (
                <dl className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-3">
                  <div className="rounded-md border p-2">
                    <dt className="text-xs text-muted-foreground">Chunks</dt>
                    <dd className="font-medium tabular-nums">{chunks.page.summary.total}</dd>
                  </div>
                  <div className="rounded-md border p-2">
                    <dt className="text-xs text-muted-foreground">Average size</dt>
                    <dd className="font-medium tabular-nums">
                      {chunks.page.summary.average_chars} chars
                    </dd>
                  </div>
                  <div className="rounded-md border p-2">
                    <dt className="text-xs text-muted-foreground">Size range</dt>
                    <dd className="font-medium tabular-nums">
                      {chunks.page.summary.min_chars}-{chunks.page.summary.max_chars} chars
                    </dd>
                  </div>
                  <div className="rounded-md border p-2">
                    <dt className="text-xs text-muted-foreground">Total text</dt>
                    <dd className="font-medium tabular-nums">
                      {chunks.page.summary.total_chars} chars
                    </dd>
                  </div>
                  <div className="rounded-md border p-2">
                    <dt className="text-xs text-muted-foreground">Pages covered</dt>
                    <dd className="font-medium tabular-nums">
                      {chunks.page.summary.page_start ?? "-"}-{chunks.page.summary.page_end ?? "-"}
                    </dd>
                  </div>
                </dl>
              )}
              <ul className="max-h-80 divide-y overflow-auto rounded-md border">
                {chunks.page.items.map((item) => (
                  <li key={item.id} className="px-3 py-2">
                    <details>
                      <summary className="cursor-pointer list-none">
                        <span className="flex flex-wrap items-center gap-2 text-sm">
                          <span className="font-medium tabular-nums">#{item.seq}</span>
                          <span className="text-xs text-muted-foreground">
                            pages {item.page_start}-{item.page_end}
                          </span>
                          <span className="text-xs text-muted-foreground">
                            {item.text.length} chars
                          </span>
                        </span>
                        <span className="mt-1 block truncate text-xs text-muted-foreground">
                          {item.text}
                        </span>
                      </summary>
                      <p className="mt-2 whitespace-pre-wrap rounded-md bg-muted/50 p-2 text-xs">
                        {item.text}
                      </p>
                    </details>
                  </li>
                ))}
              </ul>
              <Pagination
                total={chunks.page.total}
                offset={chunks.page.offset}
                limit={chunks.page.limit}
                noun="chunk"
                onOffsetChange={setChunkOffset}
              />
            </>
          )}
        </section>
      </CardContent>
    </Card>
  );
}
