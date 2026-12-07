"use client";

import { useEffect } from "react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/layout/states";

export default function Error({
  error,
  retry,
}: {
  error: Error & { digest?: string };
  retry: () => void;
}) {
  useEffect(() => {
    // Structured client telemetry can be added here; never log document text or tokens.
  }, [error]);

  return (
    <ErrorState
      description="This workspace could not be loaded. Please try again."
      requestId={error.digest}
    >
      <Button type="button" onClick={retry}>
        Try again
      </Button>
    </ErrorState>
  );
}
