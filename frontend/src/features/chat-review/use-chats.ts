"use client";

import { useQuery } from "@tanstack/react-query";
import { apiQueries } from "@/lib/api/queries";
import type { QueryFilters } from "@/lib/api/query-keys";

export function useChats(filters: QueryFilters) {
  const query = useQuery(apiQueries.adminChats(filters));
  return {
    items: query.data?.items ?? [],
    total: query.data?.total ?? 0,
    limit: query.data?.limit ?? 20,
    offset: query.data?.offset ?? 0,
    isLoading: query.isPending,
    error: query.error,
    refresh: () => query.refetch(),
  };
}

export function useChat(conversationId: string) {
  const query = useQuery(apiQueries.adminChat(conversationId));
  return {
    detail: query.data,
    isLoading: query.isPending,
    error: query.error,
    refresh: () => query.refetch(),
  };
}
