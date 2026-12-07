"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { ApiError } from "@/lib/api/client";
import {
  archiveDocument,
  reprocessDocument,
  restoreDocument,
  retryDocument,
} from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import { shouldPollDocument } from "./status";

export function useDocumentDetail(documentId: string) {
  const queryClient = useQueryClient();
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.document(documentId) });
    void queryClient.invalidateQueries({ queryKey: queryKeys.documentsRoot });
    void queryClient.invalidateQueries({ queryKey: queryKeys.adminStats });
    void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
  };
  const query = useQuery({
    ...apiQueries.document(documentId),
    refetchInterval: (current) => {
      const status = current.state.data?.document.status;
      return status === undefined || shouldPollDocument(status) ? 5_000 : false;
    },
  });
  const reprocess = useMutation({ mutationFn: reprocessDocument, onSuccess: invalidate });
  const retry = useMutation({ mutationFn: retryDocument, onSuccess: invalidate });
  const archive = useMutation({ mutationFn: archiveDocument, onSuccess: invalidate });
  const restore = useMutation({ mutationFn: restoreDocument, onSuccess: invalidate });
  const mutationError = reprocess.error ?? retry.error ?? archive.error ?? restore.error;

  return {
    detail: query.data,
    isLoading: query.isPending,
    error: query.error !== null ? adminErrorMessage(query.error, "load the document") : null,
    errorDetails: query.error instanceof ApiError ? query.error.requestId : undefined,
    message:
      mutationError === null ? null : adminErrorMessage(mutationError, "update the document"),
    mutating: reprocess.isPending || retry.isPending || archive.isPending || restore.isPending,
    refresh: () => query.refetch(),
    reprocess: (id: string) => reprocess.mutateAsync(id),
    retry: (id: string) => retry.mutateAsync(id),
    archive: (id: string) => archive.mutateAsync(id),
    restore: (id: string) => restore.mutateAsync(id),
  };
}
