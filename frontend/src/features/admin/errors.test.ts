import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api/client";
import { adminErrorMessage } from "./errors";

describe("admin error mapping", () => {
  it("maps authorization failures without leaking the backend message", () => {
    expect(adminErrorMessage(new ApiError("FORBIDDEN", "secret detail", 403), "edit the KB")).toBe(
      "You do not have permission to edit the KB.",
    );
  });

  it("maps missing items and rate limits", () => {
    expect(adminErrorMessage(new ApiError("NOT_FOUND", "", 404), "open the item")).toContain(
      "no longer available",
    );
    expect(adminErrorMessage(new ApiError("RATE_LIMITED", "", 429), "save")).toContain(
      "Too many requests",
    );
  });

  it("uses a generic message for unknown failures", () => {
    expect(adminErrorMessage(new Error("internal"), "save")).toBe(
      "Could not save. Please try again.",
    );
  });
});
