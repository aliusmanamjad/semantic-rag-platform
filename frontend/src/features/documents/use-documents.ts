"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { ApiError } from "@/lib/api/client";
import {
  archiveDocument,
  reprocessDocument,
  restoreDocument,
  retryDocument,
  scanInbox,
  uploadDocument,
} from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import type { Document } from "@/lib/api/types";
import { shouldPollDocument, type DocumentStatus } from "./status";

export type DocumentFilters = {
  kb_id?: string;
  status?: DocumentStatus;
  include_archived?: boolean;
  limit?: number;
  offset?: number;
};

export function useDocuments(filters: DocumentFilters) {
  const queryClient = useQueryClient();
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.documentsRoot });
    void queryClient.invalidateQueries({ queryKey: queryKeys.adminStats });
    void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
  };
  const query = useQuery({
    ...apiQueries.documents(filters),
    refetchInterval: (current) => {
      const items = current.state.data?.items ?? [];
      return items.some((item) => shouldPollDocument(item.status)) ? 2_000 : false;
    },
  });
  const upload = useMutation({
    mutationFn: ({ file, kbId }: { file: File; kbId: string }) => uploadDocument(file, kbId),
    onSuccess: invalidate,
  });
  const scan = useMutation({ mutationFn: scanInbox, onSuccess: invalidate });
  const reprocess = useMutation({ mutationFn: reprocessDocument, onSuccess: invalidate });
  const retry = useMutation({ mutationFn: retryDocument, onSuccess: invalidate });
  const archive = useMutation({ mutationFn: archiveDocument, onSuccess: invalidate });
  const restore = useMutation({ mutationFn: restoreDocument, onSuccess: invalidate });

  const mutationError =
    upload.error ?? scan.error ?? reprocess.error ?? retry.error ?? archive.error ?? restore.error;
  return {
    items: query.data?.items ?? [],
    total: query.data?.total ?? 0,
    limit: query.data?.limit ?? 20,
    offset: query.data?.offset ?? 0,
    isLoading: query.isPending,
    error: query.error !== null ? adminErrorMessage(query.error, "load documents") : null,
    errorDetails: query.error instanceof ApiError ? query.error.requestId : undefined,
    mutating:
      upload.isPending ||
      scan.isPending ||
      reprocess.isPending ||
      retry.isPending ||
      archive.isPending ||
      restore.isPending,
    message:
      mutationError === null ? null : adminErrorMessage(mutationError, "update the document"),
    refresh: () => query.refetch(),
    upload: (file: File, kbId: string) => upload.mutateAsync({ file, kbId }),
    scan: (kbId?: string) => scan.mutateAsync(kbId),
    reprocess: (id: string) => reprocess.mutateAsync(id),
    retry: (id: string) => retry.mutateAsync(id),
    archive: (id: string) => archive.mutateAsync(id),
    restore: (id: string) => restore.mutateAsync(id),
    clearMessage: () => {
      upload.reset();
      scan.reset();
      reprocess.reset();
      retry.reset();
      archive.reset();
      restore.reset();
    },
    lastUpload: upload.data as Document | undefined,
  };
}
