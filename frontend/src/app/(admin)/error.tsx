"use client";

import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/layout/states";

export default function Error({ error, retry }: { error: unknown; retry: () => void }) {
  const requestId =
    error instanceof Error && "digest" in error && typeof error.digest === "string"
      ? error.digest
      : undefined;

  return (
    <ErrorState
      title="Admin console unavailable"
      description="This admin view could not be loaded. Please try again."
      requestId={requestId}
    >
      <Button type="button" onClick={retry}>
        Try again
      </Button>
    </ErrorState>
  );
}
