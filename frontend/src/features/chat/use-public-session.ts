"use client";

import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { createPublicSession } from "@/lib/api/mutations";
import { chatErrorMessage } from "./errors";

export function usePublicSession() {
  const mutation = useMutation({ mutationFn: createPublicSession });
  const startedRef = useRef(false);

  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;
    mutation.mutate();
  }, [mutation]);

  return {
    ready: mutation.isSuccess,
    isPending: mutation.isPending,
    error: mutation.error !== null ? chatErrorMessage(mutation.error) : null,
    retry: () => mutation.mutate(),
  };
}
