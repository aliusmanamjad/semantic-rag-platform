import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { AuditLog } from "@/lib/api/types";
import { AuditLogTable } from "./audit-log-table";

const logs: AuditLog[] = [
  {
    id: "log-1",
    actor_user_id: "00000000-0000-4000-8000-000000000001",
    action: "USER_UPDATED",
    target: "user",
    created_at: "2026-11-29T10:00:00Z",
  },
  {
    id: "log-2",
    action: "SYSTEM_RETENTION",
    target: "document",
    created_at: "2026-11-29T11:00:00Z",
  },
];

describe("AuditLogTable", () => {
  it("renders actions, targets and a system actor for automated events", () => {
    render(<AuditLogTable items={logs} />);

    expect(screen.getByText("USER_UPDATED")).toBeInTheDocument();
    expect(screen.getByText("SYSTEM_RETENTION")).toBeInTheDocument();
    expect(screen.getByText("user")).toBeInTheDocument();
    expect(screen.getByText("system")).toBeInTheDocument();
  });
});
