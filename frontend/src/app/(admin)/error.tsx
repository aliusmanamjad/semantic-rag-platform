"use client";

import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/layout/states";

export default function Error({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <ErrorState
      title="Admin console unavailable"
      description="This admin view could not be loaded. Please try again."
    >
      <Button type="button" onClick={reset}>
        Try again
      </Button>
    </ErrorState>
  );
}
