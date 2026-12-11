"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { ingestWebCaptures } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import type { WebIngestResult } from "@/lib/api/types";

export function useWebCaptures() {
  const queryClient = useQueryClient();
  const query = useQuery(apiQueries.webCaptures());
  const ingest = useMutation({
    mutationFn: ingestWebCaptures,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.documentsRoot });
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminStats });
      void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
    },
  });

  return {
    summary: query.data,
    isLoading: query.isPending,
    error: query.error !== null ? adminErrorMessage(query.error, "load website captures") : null,
    refresh: () => query.refetch(),
    ingest: (kbId: string) => ingest.mutateAsync(kbId),
    ingesting: ingest.isPending,
    lastResult: ingest.data as WebIngestResult | undefined,
    ingestError:
      ingest.error !== null ? adminErrorMessage(ingest.error, "queue website captures") : null,
  };
}
