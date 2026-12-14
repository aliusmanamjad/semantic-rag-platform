"use client";

import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { adminErrorMessage } from "@/features/admin/errors";
import { useKnowledgeBases } from "@/features/knowledge-bases/use-knowledge-bases";
import { DocumentFiltersBar } from "./document-filters";
import { DocumentTable } from "./document-table";
import { documentStatusLabel } from "./status";
import { UploadDialog } from "./upload-dialog";
import { useDocuments, type DocumentFilters } from "./use-documents";
import { WebCaptureCard } from "./web-capture-card";

const PAGE_SIZE = 20;

interface Props {
  mode?: "admin" | "reviewer";
}

export function DocumentManager({ mode = "admin" }: Props = {}) {
  const canManage = mode === "admin";
  const [filters, setFilters] = useState<DocumentFilters>({ limit: PAGE_SIZE, offset: 0 });
  const [uploadOpen, setUploadOpen] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [scanNotice, setScanNotice] = useState<string | null>(null);
  const knowledgeBases = useKnowledgeBases();
  const documents = useDocuments(filters);

  const changeFilters = (next: DocumentFilters) => {
    setFilters({ ...next, limit: PAGE_SIZE, offset: 0 });
    setActionError(null);
    setScanNotice(null);
  };

  const runAction = async (action: () => Promise<unknown>) => {
    setActionError(null);
    try {
      await action();
    } catch (cause: unknown) {
      setActionError(adminErrorMessage(cause, "update the document"));
    }
  };

  if (documents.isLoading || knowledgeBases.isLoading) {
    return <LoadingState label="Loading documents…" />;
  }
  if (documents.error !== null) {
    return (
      <ErrorState
        title="Document library unavailable"
        description={documents.error}
        requestId={documents.errorDetails}
      >
        <Button type="button" onClick={() => void documents.refresh()}>
          Retry
        </Button>
      </ErrorState>
    );
  }

  const lastUpload = documents.lastUpload;
  const hasPrevious = documents.offset > 0;
  const hasNext = documents.offset + documents.items.length < documents.total;
  return (
    <div className="space-y-4">
      {(actionError !== null || documents.message !== null) && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {actionError ?? documents.message}
        </p>
      )}
      {scanNotice !== null && (
        <p role="status" className="rounded-md border px-3 py-2 text-sm">
          {scanNotice}
        </p>
      )}
      {lastUpload !== undefined && (
        <p role="status" className="rounded-md border px-3 py-2 text-sm">
          Upload accepted for “{lastUpload.filename}”. Current status:{" "}
          {documentStatusLabel(lastUpload.status)}. Processing is not confirmed yet.
        </p>
      )}
      <div className="flex flex-wrap justify-end gap-2">
        <Button type="button" variant="outline" onClick={() => void documents.refresh()}>
          Refresh
        </Button>
        {canManage && (
          <>
            <Button
              type="button"
              variant="outline"
              disabled={documents.mutating}
              onClick={() =>
                void runAction(async () => {
                  const result = await documents.scan();
                  setActionError(null);
                  setScanNotice(`Inbox scan queued ${result.enqueued} document(s).`);
                })
              }
            >
              Scan inbox
            </Button>
            <Button type="button" onClick={() => setUploadOpen(true)}>
              Upload PDF
            </Button>
          </>
        )}
      </div>
      <WebCaptureCard knowledgeBases={knowledgeBases.items} readOnly={!canManage} />
      <Card className="p-4">
        <DocumentFiltersBar
          knowledgeBases={knowledgeBases.items}
          filters={filters}
          onChange={changeFilters}
        />
      </Card>
      {documents.items.length === 0 ? (
        <EmptyState
          title="No documents found"
          description={
            canManage
              ? "Upload a PDF or clear the filters to see the full library."
              : "Clear the filters to see the full library."
          }
        >
          {canManage && (
            <Button type="button" onClick={() => setUploadOpen(true)}>
              Upload PDF
            </Button>
          )}
        </EmptyState>
      ) : (
        <Card>
          <DocumentTable
            items={documents.items}
            knowledgeBases={knowledgeBases.items}
            basePath={canManage ? "/admin" : "/reviewer"}
            canManageArchive={canManage}
            onRetry={(id) =>
              void runAction(async () => {
                await documents.retry(id);
              })
            }
            onReprocess={(id) =>
              void runAction(async () => {
                await documents.reprocess(id);
              })
            }
            onArchive={(id) =>
              void runAction(async () => {
                await documents.archive(id);
              })
            }
            onRestore={(id) =>
              void runAction(async () => {
                await documents.restore(id);
              })
            }
          />
        </Card>
      )}
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>{documents.total} document(s)</span>
        <div className="flex gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={!hasPrevious}
            onClick={() =>
              setFilters({ ...filters, offset: Math.max(0, documents.offset - PAGE_SIZE) })
            }
          >
            Previous
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={!hasNext}
            onClick={() => setFilters({ ...filters, offset: documents.offset + PAGE_SIZE })}
          >
            Next
          </Button>
        </div>
      </div>
      <UploadDialog
        key={uploadOpen ? "open" : "closed"}
        open={uploadOpen}
        onOpenChange={setUploadOpen}
        knowledgeBases={knowledgeBases.items}
        onUpload={async (file, kbId) => {
          await documents.upload(file, kbId);
          setActionError(null);
        }}
      />
    </div>
  );
}
