import { describe, expect, it } from "vitest";
import { knowledgeBaseSchema } from "./schemas";

describe("knowledge base schema", () => {
  it("requires a name and an access level", () => {
    expect(knowledgeBaseSchema.safeParse({ name: "", access_level: "private" }).success).toBe(
      false,
    );
  });

  it("accepts all configured access levels", () => {
    for (const access_level of ["private", "authenticated", "public"]) {
      expect(knowledgeBaseSchema.safeParse({ name: "Manuals", access_level }).success).toBe(true);
    }
  });

  it("rejects unknown access levels", () => {
    expect(
      knowledgeBaseSchema.safeParse({ name: "Manuals", access_level: "everyone" }).success,
    ).toBe(false);
  });
});
