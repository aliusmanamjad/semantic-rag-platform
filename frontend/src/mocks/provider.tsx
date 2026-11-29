"use client";

import { useEffect, useState, type ReactNode } from "react";
import { MockBanner } from "@/components/dev/mock-banner";
import { mockModeEnabled } from "./config";

export function ApiMockProvider({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(!mockModeEnabled);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!mockModeEnabled) return;
    let active = true;
    void import("./browser")
      .then(async ({ startMockWorker }) => {
        await startMockWorker();
        if (active) setReady(true);
      })
      .catch((cause: unknown) => {
        if (!active) return;
        setError(cause instanceof Error ? cause.message : "Mock API failed to start");
        setReady(true);
      });
    return () => {
      active = false;
    };
  }, []);

  if (!ready) return null;
  return (
    <>
      {mockModeEnabled && <MockBanner />}
      {error !== null && (
        <div role="alert" className="bg-destructive px-4 py-2 text-center text-sm text-white">
          {error}
        </div>
      )}
      {children}
    </>
  );
}
