"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { createApiClient, revokeApiClient } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import type { ApiClient, ApiClientWithKey, ApiClientWrite } from "@/lib/api/types";

export interface ApiClientsController {
  items: ApiClient[];
  isLoading: boolean;
  error: string | null;
  mutating: boolean;
  refresh: () => Promise<void>;
  create: (body: ApiClientWrite) => Promise<ApiClientWithKey>;
  revoke: (id: string) => Promise<void>;
  message: string | null;
}

export function useApiClients(): ApiClientsController {
  const queryClient = useQueryClient();
  const query = useQuery(apiQueries.apiClients());
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.apiClients });
    void queryClient.invalidateQueries({ queryKey: queryKeys.adminStats });
    void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
  };
  const create = useMutation({ mutationFn: createApiClient, onSuccess: invalidate });
  const revoke = useMutation({ mutationFn: revokeApiClient, onSuccess: invalidate });

  const error = query.error === null ? null : adminErrorMessage(query.error, "load API clients");
  const mutationError =
    create.error !== null
      ? adminErrorMessage(create.error, "create the API key")
      : revoke.error !== null
        ? adminErrorMessage(revoke.error, "revoke the API key")
        : null;

  return {
    items: query.data ?? [],
    isLoading: query.isPending,
    error,
    mutating: create.isPending || revoke.isPending,
    refresh: async () => {
      await query.refetch();
    },
    create: (body) => create.mutateAsync(body),
    revoke: (id) => revoke.mutateAsync(id),
    message: mutationError,
  };
}
