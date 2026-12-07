"use client";

import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/layout/states";

export default function Error({ retry }: { error: unknown; retry: () => void }) {
  return (
    <main className="mx-auto flex min-h-[60vh] max-w-xl items-center px-4 py-16">
      <ErrorState
        title="Public chat unavailable"
        description="This public view could not be loaded. Please try again."
      >
        <Button type="button" onClick={retry}>
          Try again
        </Button>
      </ErrorState>
    </main>
  );
}
