import { describe, expect, it } from "vitest";
import { toUserPatch, userAccessSchema } from "./schemas";

describe("user access schema", () => {
  it("rejects unknown roles and statuses", () => {
    expect(userAccessSchema.safeParse({ role: "owner", status: "active" }).success).toBe(false);
    expect(userAccessSchema.safeParse({ role: "user", status: "paused" }).success).toBe(false);
  });

  it("accepts the reviewer role", () => {
    expect(userAccessSchema.safeParse({ role: "reviewer", status: "active" }).success).toBe(true);
  });

  it("maps the form status to the API active flag", () => {
    expect(toUserPatch({ role: "admin", status: "active" })).toEqual({
      role: "admin",
      is_active: true,
    });
    expect(toUserPatch({ role: "user", status: "inactive" })).toEqual({
      role: "user",
      is_active: false,
    });
  });
});
