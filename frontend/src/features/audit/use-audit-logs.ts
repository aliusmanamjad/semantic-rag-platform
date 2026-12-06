"use client";

import { useQuery } from "@tanstack/react-query";
import { adminErrorMessage } from "@/features/admin/errors";
import { apiQueries } from "@/lib/api/queries";
import type { QueryFilters } from "@/lib/api/query-keys";
import type { AuditLog } from "@/lib/api/types";

export const AUDIT_PAGE_SIZE = 20;

export interface AuditFilters {
  action?: string;
  target?: string;
  offset?: number;
}

export interface AuditLogsController {
  items: AuditLog[];
  total: number;
  offset: number;
  limit: number;
  isLoading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
}

export function useAuditLogs(filters: AuditFilters): AuditLogsController {
  const offset = filters.offset ?? 0;
  const queryFilters: QueryFilters = {
    limit: AUDIT_PAGE_SIZE,
    offset,
    action: filters.action,
    target: filters.target,
  };
  const query = useQuery(apiQueries.auditLogs(queryFilters));

  return {
    items: query.data?.items ?? [],
    total: query.data?.total ?? 0,
    offset,
    limit: AUDIT_PAGE_SIZE,
    isLoading: query.isPending,
    error: query.error === null ? null : adminErrorMessage(query.error, "load the audit log"),
    refresh: async () => {
      await query.refetch();
    },
  };
}
