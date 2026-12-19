"use client";

import { useQuery } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { apiQueries } from "@/lib/api/queries";

export function useDocumentChunks(documentId: string | null, offset: number, limit: number) {
  const query = useQuery({
    ...apiQueries.documentChunks(documentId ?? "", { limit, offset }),
    enabled: documentId !== null,
  });
  return {
    page: query.data,
    isLoading: query.isPending && documentId !== null,
    error: query.error !== null ? adminErrorMessage(query.error, "load document chunks") : null,
    refresh: () => query.refetch(),
  };
}
