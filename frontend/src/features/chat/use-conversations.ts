"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createConversation, deleteConversation, updateConversation } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { queryKeys } from "@/lib/api/query-keys";
import type { Conversation } from "@/lib/api/types";
import { conversationErrorMessage } from "./errors";

export interface ConversationsController {
  conversations: Conversation[];
  isLoading: boolean;
  error: string | null;
  create: () => Promise<Conversation>;
  rename: (id: string, title: string) => Promise<void>;
  remove: (id: string) => Promise<void>;
  refresh: () => Promise<void>;
}

export function useConversations(enabled: boolean): ConversationsController {
  const queryClient = useQueryClient();
  const query = useQuery({ ...apiQueries.conversations(), enabled });
  const invalidate = async () => {
    await queryClient.invalidateQueries({ queryKey: queryKeys.conversationsRoot });
  };
  const createMutation = useMutation({
    mutationFn: () => createConversation(),
    onSuccess: invalidate,
  });
  const renameMutation = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) => updateConversation(id, title),
    onSuccess: invalidate,
  });
  const deleteMutation = useMutation({
    mutationFn: (id: string) => deleteConversation(id),
    onSuccess: invalidate,
  });

  return {
    conversations: query.data?.items ?? [],
    isLoading: enabled && query.isPending,
    error: enabled && query.error !== null ? conversationErrorMessage(query.error, "load") : null,
    create: () => createMutation.mutateAsync(),
    rename: async (id, title) => {
      await renameMutation.mutateAsync({ id, title });
    },
    remove: (id) => deleteMutation.mutateAsync(id),
    refresh: async () => {
      await invalidate();
    },
  };
}
