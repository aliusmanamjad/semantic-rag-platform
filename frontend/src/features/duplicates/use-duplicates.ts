"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { ApiError } from "@/lib/api/client";
import { decideDuplicate } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import type { DuplicateCandidate, DuplicateDecision } from "@/lib/api/types";

export type DuplicateStatus = DuplicateCandidate["status"];

export type DuplicateFilters = {
  status?: DuplicateStatus;
  limit?: number;
  offset?: number;
};

export function useDuplicates(filters: DuplicateFilters) {
  const queryClient = useQueryClient();
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.duplicatesRoot });
    void queryClient.invalidateQueries({ queryKey: queryKeys.adminStats });
    void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
  };
  const query = useQuery(apiQueries.duplicates(filters));
  const decide = useMutation({
    mutationFn: ({ id, body }: { id: string; body: DuplicateDecision }) =>
      decideDuplicate(id, body),
    onSuccess: invalidate,
  });

  return {
    items: query.data?.items ?? [],
    total: query.data?.total ?? 0,
    offset: query.data?.offset ?? 0,
    isLoading: query.isPending,
    error:
      query.error !== null ? adminErrorMessage(query.error, "load duplicate candidates") : null,
    errorDetails: query.error instanceof ApiError ? query.error.requestId : undefined,
    message: decide.error === null ? null : adminErrorMessage(decide.error, "save the decision"),
    mutating: decide.isPending,
    refresh: () => query.refetch(),
    decide: (id: string, body: DuplicateDecision) => decide.mutateAsync({ id, body }),
  };
}
