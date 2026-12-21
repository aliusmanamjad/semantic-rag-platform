"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import {
  assignLlm,
  createLlmModel,
  deleteLlmModel,
  setLlmAssignmentActive,
  unassignLlm,
  updateLlmModel,
} from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import type { LlmAssignmentWrite, LlmModelPatch, LlmModelWrite } from "@/lib/api/types";

export function useLlmModels() {
  const queryClient = useQueryClient();
  const models = useQuery(apiQueries.llmModels());
  const assignments = useQuery(apiQueries.llmAssignments());
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.llmModels });
    void queryClient.invalidateQueries({ queryKey: queryKeys.llmAssignments });
  };
  const create = useMutation({ mutationFn: createLlmModel, onSuccess: invalidate });
  const update = useMutation({
    mutationFn: ({ id, body }: { id: string; body: LlmModelPatch }) => updateLlmModel(id, body),
    onSuccess: invalidate,
  });
  const remove = useMutation({ mutationFn: deleteLlmModel, onSuccess: invalidate });
  const assign = useMutation({ mutationFn: assignLlm, onSuccess: invalidate });
  const unassign = useMutation({ mutationFn: unassignLlm, onSuccess: invalidate });
  const setActive = useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) =>
      setLlmAssignmentActive(id, isActive),
    onSuccess: invalidate,
  });
  const mutationError =
    create.error ??
    update.error ??
    remove.error ??
    assign.error ??
    unassign.error ??
    setActive.error;
  const queryError = models.error ?? assignments.error;

  return {
    models: models.data ?? [],
    assignments: assignments.data ?? [],
    isLoading: models.isPending || assignments.isPending,
    error: queryError === null ? null : adminErrorMessage(queryError, "load language models"),
    message:
      mutationError === null ? null : adminErrorMessage(mutationError, "update language models"),
    mutating:
      create.isPending ||
      update.isPending ||
      remove.isPending ||
      assign.isPending ||
      unassign.isPending ||
      setActive.isPending,
    refresh: () => {
      void models.refetch();
      void assignments.refetch();
    },
    create: (body: LlmModelWrite) => create.mutateAsync(body),
    update: (id: string, body: LlmModelPatch) => update.mutateAsync({ id, body }),
    remove: (id: string) => remove.mutateAsync(id),
    assign: (body: LlmAssignmentWrite) => assign.mutateAsync(body),
    unassign: (id: string) => unassign.mutateAsync(id),
    setActive: (id: string, isActive: boolean) => setActive.mutateAsync({ id, isActive }),
  };
}
