import { describe, expect, it } from "vitest";
import { ApiError } from "./client";
import { isRetryableError, shouldRetryQuery } from "./retry";

describe("query retry policy", () => {
  it("retries transient failures once", () => {
    expect(shouldRetryQuery(0, new ApiError("SERVER", "boom", 503))).toBe(true);
    expect(shouldRetryQuery(0, new ApiError("TIMEOUT", "slow", 0))).toBe(true);
    expect(shouldRetryQuery(0, new TypeError("Failed to fetch"))).toBe(true);
    expect(shouldRetryQuery(1, new ApiError("SERVER", "boom", 503))).toBe(false);
  });

  it("does not retry permanent client errors", () => {
    for (const status of [400, 401, 403, 404, 409, 422]) {
      expect(isRetryableError(new ApiError("CLIENT", "no", status))).toBe(false);
      expect(shouldRetryQuery(0, new ApiError("CLIENT", "no", status))).toBe(false);
    }
  });

  it("treats rate limiting and gateway failures as transient", () => {
    expect(isRetryableError(new ApiError("RATE", "wait", 429))).toBe(true);
    expect(isRetryableError(new ApiError("GATEWAY", "bad", 502))).toBe(true);
    expect(isRetryableError(new ApiError("GATEWAY", "bad", 504))).toBe(true);
  });
});
