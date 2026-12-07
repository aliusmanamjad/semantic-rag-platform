"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createKnowledgeBase, deleteKnowledgeBase, updateKnowledgeBase } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import type { KnowledgeBase, KnowledgeBaseWrite } from "@/lib/api/types";
import { adminErrorMessage } from "@/features/admin/errors";

export interface KnowledgeBasesController {
  items: KnowledgeBase[];
  isLoading: boolean;
  error: string | null;
  mutating: boolean;
  refresh: () => Promise<void>;
  create: (body: KnowledgeBaseWrite) => Promise<KnowledgeBase>;
  update: (id: string, body: KnowledgeBaseWrite) => Promise<KnowledgeBase>;
  remove: (id: string) => Promise<void>;
  message: string | null;
  clearMessage: () => void;
}

export function useKnowledgeBases(): KnowledgeBasesController {
  const queryClient = useQueryClient();
  const query = useQuery(apiQueries.knowledgeBases());
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.knowledgeBases });
    void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogsRoot });
  };
  const create = useMutation({ mutationFn: createKnowledgeBase, onSuccess: invalidate });
  const update = useMutation({
    mutationFn: ({ id, body }: { id: string; body: KnowledgeBaseWrite }) =>
      updateKnowledgeBase(id, body),
    onSuccess: invalidate,
  });
  const remove = useMutation({ mutationFn: deleteKnowledgeBase, onSuccess: invalidate });

  const error =
    query.error !== null ? adminErrorMessage(query.error, "load knowledge bases") : null;
  const mutationError = create.error ?? update.error ?? remove.error;
  const message =
    mutationError === null ? null : adminErrorMessage(mutationError, "save the knowledge base");

  return {
    items: query.data ?? [],
    isLoading: query.isPending,
    error,
    mutating: create.isPending || update.isPending || remove.isPending,
    refresh: async () => {
      await query.refetch();
    },
    create: (body) => create.mutateAsync(body),
    update: (id, body) => update.mutateAsync({ id, body }),
    remove: (id) => remove.mutateAsync(id),
    message,
    clearMessage: () => {
      create.reset();
      update.reset();
      remove.reset();
    },
  };
}
