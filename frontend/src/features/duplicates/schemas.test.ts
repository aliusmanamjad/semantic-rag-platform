import { describe, expect, it } from "vitest";
import { duplicateDecisionSchema } from "./schemas";

describe("duplicate decision schema", () => {
  it("requires an approved or rejected outcome", () => {
    expect(duplicateDecisionSchema.safeParse({ outcome: "PENDING" }).success).toBe(false);
    expect(duplicateDecisionSchema.safeParse({ outcome: "REJECTED" }).success).toBe(true);
  });

  it("limits the optional note", () => {
    expect(
      duplicateDecisionSchema.safeParse({ outcome: "APPROVED", note: "x".repeat(501) }).success,
    ).toBe(false);
    expect(duplicateDecisionSchema.safeParse({ outcome: "APPROVED", note: "Merged" }).success).toBe(
      true,
    );
  });
});
