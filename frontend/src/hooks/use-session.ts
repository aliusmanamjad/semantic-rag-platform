"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import { shouldRetryQuery } from "@/lib/api/retry";

export function useSession() {
  const queryClient = useQueryClient();
  const query = useQuery({
    ...apiQueries.me(),
    staleTime: 60_000,
    retry: shouldRetryQuery,
  });

  return {
    user: query.data,
    isPending: query.isPending,
    isAuthenticated: query.data !== undefined,
    error: query.error,
    refresh: query.refetch,
    invalidate: () => queryClient.invalidateQueries({ queryKey: queryKeys.me }),
    queryKey: queryKeys.me,
  };
}
