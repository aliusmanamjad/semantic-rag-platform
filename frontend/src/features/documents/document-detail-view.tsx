"use client";

import { ExternalLink } from "lucide-react";
import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { adminErrorMessage } from "@/features/admin/errors";
import { documentStatusLabel } from "./status";
import { DocumentStatusBadge } from "./status-badge";
import { ExtractionTable, JobTable, VersionTable } from "./document-detail-sections";
import { OcrAttentionCard } from "./ocr-attention-card";
import { PipelinePanel } from "./pipeline-panel";
import { SourceProvenance } from "./source-provenance";
import { useDocumentDetail } from "./use-document-detail";

function SummaryRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-wrap justify-between gap-2 border-b py-2 last:border-0">
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className="max-w-full break-all text-sm font-medium">{value}</span>
    </div>
  );
}

export function DocumentDetailView({
  documentId,
  canManageArchive = true,
}: {
  documentId: string;
  canManageArchive?: boolean;
}) {
  const controller = useDocumentDetail(documentId);
  const [actionError, setActionError] = useState<string | null>(null);

  if (controller.isLoading || controller.detail === undefined) {
    return <LoadingState label="Loading document detail…" />;
  }
  if (controller.error !== null) {
    return (
      <ErrorState
        title="Document unavailable"
        description={controller.error}
        requestId={controller.errorDetails}
      >
        <Button type="button" onClick={() => void controller.refresh()}>
          Retry
        </Button>
      </ErrorState>
    );
  }

  const { document, provenance, versions, jobs, page_extractions: extractions } = controller.detail;
  const run = async (action: () => Promise<unknown>) => {
    setActionError(null);
    try {
      await action();
    } catch (cause: unknown) {
      setActionError(adminErrorMessage(cause, "update the document"));
    }
  };

  return (
    <div className="space-y-6">
      {(actionError !== null || controller.message !== null) && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {actionError ?? controller.message}
        </p>
      )}
      <Card>
        <CardHeader>
          <CardTitle>{document.title}</CardTitle>
          <CardDescription>{document.filename}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <DocumentStatusBadge status={document.status} />
            <span className="text-xs text-muted-foreground">
              Updated {new Date(document.updated_at).toLocaleString()}
            </span>
          </div>
          <div>
            <SummaryRow label="Status" value={documentStatusLabel(document.status)} />
            <SummaryRow label="Document ID" value={document.id} />
            <SummaryRow label="SHA-256" value={document.sha256 ?? "Not reported"} />
            <SummaryRow label="Pages" value={String(document.page_count ?? "—")} />
            <SummaryRow
              label="Active version"
              value={document.active_version_id ?? "Not assigned"}
            />
            {document.source_url !== undefined && document.source_url !== null && (
              <div className="flex flex-wrap justify-between gap-2 border-b py-2">
                <span className="text-sm text-muted-foreground">Website source</span>
                <a
                  href={document.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex max-w-full items-center gap-1 break-all text-sm font-medium text-primary hover:underline"
                >
                  {document.source_url}
                  <ExternalLink className="size-3 shrink-0" aria-hidden="true" />
                </a>
              </div>
            )}
            {document.archived_at !== undefined && document.archived_at !== null && (
              <>
                <SummaryRow
                  label="Archived"
                  value={new Date(document.archived_at).toLocaleString()}
                />
                <SummaryRow label="Archived by" value={document.archived_by ?? "Unknown"} />
              </>
            )}
          </div>
          {document.error_code !== undefined && document.error_code !== null && (
            <div role="alert" className="rounded-md border border-destructive px-3 py-2 text-sm">
              <p className="font-medium">{document.error_code}</p>
              {document.error_message !== undefined && document.error_message !== null && (
                <p className="text-muted-foreground">{document.error_message}</p>
              )}
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="outline"
              disabled={controller.mutating}
              onClick={() => void controller.refresh()}
            >
              Refresh status
            </Button>
            {document.archived_at === undefined || document.archived_at === null ? (
              <>
                {document.status === "FAILED" && (
                  <Button
                    type="button"
                    disabled={controller.mutating}
                    onClick={() => void run(async () => controller.retry(document.id))}
                  >
                    Retry
                  </Button>
                )}
                {(document.status === "INDEXED" || document.status === "REJECTED") && (
                  <Button
                    type="button"
                    variant="secondary"
                    disabled={controller.mutating}
                    onClick={() => void run(async () => controller.reprocess(document.id))}
                  >
                    Reprocess
                  </Button>
                )}
                {canManageArchive && (
                  <Button
                    type="button"
                    variant="outline"
                    disabled={controller.mutating}
                    onClick={() => void run(async () => controller.archive(document.id))}
                  >
                    Archive
                  </Button>
                )}
              </>
            ) : canManageArchive ? (
              <Button
                type="button"
                disabled={controller.mutating}
                onClick={() => void run(async () => controller.restore(document.id))}
              >
                Restore
              </Button>
            ) : null}
          </div>
        </CardContent>
      </Card>

      <SourceProvenance provenance={provenance} />

      <section aria-labelledby="pipeline-heading" className="space-y-3">
        <h2 id="pipeline-heading" className="text-lg font-semibold">
          Semantic-RAG pipeline
        </h2>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Processing steps</CardTitle>
            <CardDescription>
              Live status from the processing jobs, plus the active RAG configuration. Refreshes
              while the document is in flight.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <PipelinePanel jobs={jobs} status={document.status} />
          </CardContent>
        </Card>
      </section>

      <section aria-labelledby="ocr-attention-heading" className="space-y-3">
        <h2 id="ocr-attention-heading" className="text-lg font-semibold">
          OCR attention
        </h2>
        <OcrAttentionCard pages={extractions} />
      </section>

      <section aria-labelledby="versions-heading" className="space-y-3">
        <h2 id="versions-heading" className="text-lg font-semibold">
          Versions
        </h2>
        {versions.length === 0 ? (
          <EmptyState
            title="No versions yet"
            description="Versions appear after ingestion starts."
          />
        ) : (
          <Card>
            <VersionTable versions={versions} />
          </Card>
        )}
      </section>

      <section aria-labelledby="jobs-heading" className="space-y-3">
        <h2 id="jobs-heading" className="text-lg font-semibold">
          Processing jobs
        </h2>
        {jobs.length === 0 ? (
          <EmptyState title="No jobs yet" description="Jobs appear once processing begins." />
        ) : (
          <Card>
            <JobTable jobs={jobs} />
          </Card>
        )}
      </section>

      <section aria-labelledby="extraction-heading" className="space-y-3">
        <h2 id="extraction-heading" className="text-lg font-semibold">
          Page extraction
        </h2>
        {extractions.length === 0 ? (
          <EmptyState title="No page data yet" description="Extraction results appear per page." />
        ) : (
          <Card>
            <ExtractionTable pages={extractions} />
          </Card>
        )}
      </section>
    </div>
  );
}
