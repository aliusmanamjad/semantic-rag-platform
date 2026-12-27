"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { createPublicSession, registerUatIdentity } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import { chatErrorMessage } from "./errors";

export function usePublicSession() {
  const queryClient = useQueryClient();
  const mutation = useMutation({ mutationFn: createPublicSession });
  const startedRef = useRef(false);
  const [registerError, setRegisterError] = useState<string | null>(null);

  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;
    mutation.mutate();
  }, [mutation]);

  const identityQuery = useQuery({
    ...apiQueries.uatIdentity(),
    enabled: mutation.isSuccess,
    retry: false,
  });

  const registerMutation = useMutation({
    mutationFn: registerUatIdentity,
    onSuccess: async () => {
      setRegisterError(null);
      await queryClient.invalidateQueries({ queryKey: ["uat", "identity"] });
    },
    onError: (cause) => setRegisterError(chatErrorMessage(cause)),
  });

  const identity = identityQuery.data ?? null;

  return {
    ready: mutation.isSuccess,
    isPending: mutation.isPending,
    error: mutation.error !== null ? chatErrorMessage(mutation.error) : null,
    retry: () => mutation.mutate(),
    identity,
    identityLoading: mutation.isSuccess && identityQuery.isPending,
    registered: Boolean(identity?.name && identity?.contact),
    register: (name: string, contact: string) => registerMutation.mutate({ name, contact }),
    registering: registerMutation.isPending,
    registerError,
  };
}
