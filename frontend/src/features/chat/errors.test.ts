import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api/client";
import { chatErrorMessage, conversationErrorMessage, streamErrorMessage } from "./errors";

describe("chat error messages", () => {
  it("maps abort and known HTTP failures", () => {
    expect(chatErrorMessage(new DOMException("Aborted", "AbortError"))).toContain("stopped");
    expect(chatErrorMessage(new ApiError("NOT_FOUND", "", 404))).toBe(
      "Public chat is unavailable.",
    );
    expect(chatErrorMessage(new ApiError("RATE_LIMITED", "", 429))).toContain("Too many requests");
    expect(chatErrorMessage(new ApiError("DOWN", "", 503))).toContain("unavailable");
  });

  it("maps stream error wire codes", () => {
    expect(streamErrorMessage({ type: "error", code: "RATE_LIMITED", message: "" })).toContain(
      "Too many requests",
    );
    expect(streamErrorMessage({ type: "error", code: "LLM_UNAVAILABLE", message: "" })).toContain(
      "unavailable",
    );
    expect(
      streamErrorMessage({ type: "error", code: "SERVICE_UNAVAILABLE", message: "" }),
    ).toContain("unavailable");
    expect(streamErrorMessage({ type: "error", code: "UNKNOWN", message: "" })).toContain(
      "stream ended",
    );
  });

  it("maps conversation mutation failures", () => {
    expect(conversationErrorMessage(new ApiError("NOT_FOUND", "", 404), "rename")).toContain(
      "no longer available",
    );
    expect(conversationErrorMessage(new Error("boom"), "create")).toContain("create");
  });
});
