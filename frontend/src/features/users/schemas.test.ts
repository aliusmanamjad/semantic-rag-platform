import { describe, expect, it } from "vitest";
import { toUserPatch, userAccessSchema } from "./schemas";

describe("user access schema", () => {
  it("rejects unknown roles and statuses", () => {
    expect(
      userAccessSchema.safeParse({ role: "owner", status: "active", kb_ids: [] }).success,
    ).toBe(false);
    expect(userAccessSchema.safeParse({ role: "user", status: "paused", kb_ids: [] }).success).toBe(
      false,
    );
  });

  it("accepts the reviewer role", () => {
    expect(
      userAccessSchema.safeParse({ role: "reviewer", status: "active", kb_ids: ["kb-1"] }).success,
    ).toBe(true);
  });

  it("maps the form status to the API active flag", () => {
    expect(toUserPatch({ role: "admin", status: "active", kb_ids: [] })).toEqual({
      role: "admin",
      is_active: true,
    });
    expect(toUserPatch({ role: "user", status: "inactive", kb_ids: [] })).toEqual({
      role: "user",
      is_active: false,
    });
  });
});
