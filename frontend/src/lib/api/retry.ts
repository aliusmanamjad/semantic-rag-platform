import { ApiError } from "./client";

// Transport-level retries are only safe for transient failures. A 4xx (except
// 408/425/429) is a permanent answer from the API and retrying it just hides
// the real error from the user.
const RETRYABLE_STATUSES = new Set([408, 425, 429, 500, 502, 503, 504]);
const MAX_QUERY_RETRIES = 1;

export function isRetryableError(error: unknown): boolean {
  if (error instanceof ApiError) {
    // status 0 covers TIMEOUT and other transport failures surfaced by apiFetch.
    return error.status === 0 || RETRYABLE_STATUSES.has(error.status);
  }
  // fetch() rejects with a TypeError for network failures; those are transient.
  return true;
}

export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  return failureCount < MAX_QUERY_RETRIES && isRetryableError(error);
}
