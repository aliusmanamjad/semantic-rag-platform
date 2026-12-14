import { describe, expect, it } from "vitest";
import { apiClientWithKeySchema, auditLogPageSchema, userPageSchema } from "./schemas";

const page = { total: 1, limit: 20, offset: 0 };

describe("F6 admin page schemas", () => {
  it("parses a user page and rejects an unknown role", () => {
    const valid = userPageSchema.safeParse({
      ...page,
      items: [
        {
          id: "user-1",
          email: "admin@example.invalid",
          role: "admin",
          is_active: true,
          created_at: "2026-11-29T10:00:00Z",
        },
      ],
    });
    expect(valid.success).toBe(true);

    expect(
      userPageSchema.safeParse({
        ...page,
        items: [
          {
            id: "user-2",
            email: "reviewer@example.invalid",
            role: "reviewer",
            is_active: true,
            created_at: "2026-11-29T10:00:00Z",
          },
        ],
      }).success,
    ).toBe(true);

    const invalid = userPageSchema.safeParse({
      ...page,
      items: [
        {
          id: "user-1",
          email: "admin@example.invalid",
          role: "owner",
          is_active: true,
          created_at: "2026-11-29T10:00:00Z",
        },
      ],
    });
    expect(invalid.success).toBe(false);
  });

  it("parses audit logs and tolerates a missing actor for system events", () => {
    const parsed = auditLogPageSchema.safeParse({
      ...page,
      items: [
        {
          id: "log-1",
          action: "SYSTEM_RETENTION",
          target: "document",
          created_at: "2026-11-29T10:00:00Z",
        },
      ],
    });
    expect(parsed.success).toBe(true);
  });

  it("requires a one-time key on the create response", () => {
    const base = {
      id: "client-1",
      name: "Analytics",
      kb_ids: ["kb-1"],
      created_at: "2026-11-29T10:00:00Z",
    };
    expect(apiClientWithKeySchema.safeParse(base).success).toBe(false);
    expect(apiClientWithKeySchema.safeParse({ ...base, key: "one-time" }).success).toBe(true);
  });
});
