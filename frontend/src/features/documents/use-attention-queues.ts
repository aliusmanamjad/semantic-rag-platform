"use client";

import { useQuery } from "@tanstack/react-query";
import { apiQueries } from "@/lib/api/queries";

const QUEUE_LIMIT = 5;

export function useAttentionQueues() {
  const ocr = useQuery(apiQueries.ocrAttention({ limit: QUEUE_LIMIT }));
  const failed = useQuery(apiQueries.failedJobAttention({ limit: QUEUE_LIMIT }));
  return { ocr, failed };
}
