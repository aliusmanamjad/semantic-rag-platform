import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api/client";
import { authErrorMessage } from "./errors";

describe("authErrorMessage", () => {
  it("does not expose server messages for invalid credentials", () => {
    const error = new ApiError("INVALID_CREDENTIALS", "That email is not registered", 401);
    expect(authErrorMessage(error, "login")).toBe(
      "Unable to sign in. Check your details and try again.",
    );
  });

  it("uses a dedicated rate-limit message for both actions", () => {
    const error = new ApiError("RATE_LIMITED", "Slow down", 429);
    expect(authErrorMessage(error, "login")).toBe("Too many attempts. Please try again later.");
    expect(authErrorMessage(error, "register")).toBe("Too many attempts. Please try again later.");
  });
});
