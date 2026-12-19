"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { useSession } from "@/hooks/use-session";
import { setUserKbAccess, updateUser } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys, type QueryFilters } from "@/lib/api/query-keys";
import type { User, UserKbAccess, UserPatch } from "@/lib/api/types";

const PAGE_SIZE = 20;

export interface UsersController {
  items: User[];
  total: number;
  offset: number;
  limit: number;
  isLoading: boolean;
  error: string | null;
  mutating: boolean;
  refresh: () => Promise<void>;
  update: (id: string, body: UserPatch) => Promise<User>;
  updateKbAccess: (id: string, kbIds: string[]) => Promise<UserKbAccess>;
  message: string | null;
  clearMessage: () => void;
  currentUserId?: string;
}

export function useUsers(offset: number): UsersController {
  const queryClient = useQueryClient();
  const session = useSession();
  const filters: QueryFilters = { limit: PAGE_SIZE, offset };
  const query = useQuery(apiQueries.users(filters));
  const update = useMutation({
    mutationFn: ({ id, body }: { id: string; body: UserPatch }) => updateUser(id, body),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.usersRoot });
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminStats });
      void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
    },
  });
  const kbAccess = useMutation({
    mutationFn: ({ id, kbIds }: { id: string; kbIds: string[] }) => setUserKbAccess(id, kbIds),
    onSuccess: (_data, variables) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.userKbAccess(variables.id) });
      void queryClient.invalidateQueries({ queryKey: queryKeys.usersRoot });
      void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
    },
  });

  const error = query.error === null ? null : adminErrorMessage(query.error, "load users");
  const mutationError = update.error ?? kbAccess.error;
  const message =
    mutationError === null ? null : adminErrorMessage(mutationError, "update user access");

  return {
    items: query.data?.items ?? [],
    total: query.data?.total ?? 0,
    offset,
    limit: PAGE_SIZE,
    isLoading: query.isPending,
    error,
    mutating: update.isPending || kbAccess.isPending,
    refresh: async () => {
      await query.refetch();
    },
    update: (id, body) => update.mutateAsync({ id, body }),
    updateKbAccess: (id, kbIds) => kbAccess.mutateAsync({ id, kbIds }),
    message,
    clearMessage: () => {
      update.reset();
      kbAccess.reset();
    },
    currentUserId: session.user?.id,
  };
}
