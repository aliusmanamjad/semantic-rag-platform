import { describe, expect, it } from "vitest";
import { loginSchema, registerSchema } from "./schemas";

describe("auth schemas", () => {
  it("requires a valid email and a password for login", () => {
    const result = loginSchema.safeParse({ email: "not-an-email", password: "" });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues.map((issue) => issue.message)).toEqual([
        "Enter a valid email address",
        "Enter your password",
      ]);
    }
  });

  it("requires a 12-character password for registration", () => {
    expect(
      registerSchema.safeParse({ email: "user@example.invalid", password: "short" }).success,
    ).toBe(false);
    expect(
      registerSchema.safeParse({ email: "user@example.invalid", password: "long-enough-pass" })
        .success,
    ).toBe(true);
  });
});
