import { setupWorker } from "msw/browser";
import { handlers } from "./handlers";

const worker = setupWorker(...handlers);

// React Strict Mode runs effects twice in development; MSW v3 cannot start a
// worker twice. Memoize the start promise so both effects await one start.
let startPromise: Promise<void> | null = null;

export function startMockWorker(): Promise<void> {
  startPromise ??= worker.start({ onUnhandledFrame: "bypass", quiet: true }).then(() => undefined);
  return startPromise;
}
