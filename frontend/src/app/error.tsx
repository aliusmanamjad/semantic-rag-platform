"use client";

import { ApiError } from "@/lib/api/client";
import { AppShell } from "@/components/layout/app-shell";
import { ErrorState } from "@/components/layout/states";
import { Topbar } from "@/components/layout/topbar";
import { Button } from "@/components/ui/button";

interface ErrorPageProps {
  error: unknown;
  retry: () => void;
}

export default function ErrorPage({ error, retry }: ErrorPageProps) {
  const requestId =
    error instanceof ApiError
      ? error.requestId
      : error instanceof Error && "digest" in error && typeof error.digest === "string"
        ? error.digest
        : undefined;

  return (
    <AppShell topbar={<Topbar />}>
      <ErrorState
        description="This view could not be loaded. Try again, or return home if the problem continues."
        requestId={requestId === "" ? undefined : requestId}
      >
        <Button type="button" onClick={retry}>
          Try again
        </Button>
      </ErrorState>
    </AppShell>
  );
}
