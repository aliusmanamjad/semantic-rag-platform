import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { User } from "@/lib/api/types";
import { UserTable } from "./user-table";

const users: User[] = [
  {
    id: "user-1",
    email: "admin@example.invalid",
    role: "admin",
    is_active: true,
    created_at: "2026-11-29T10:00:00Z",
  },
  {
    id: "user-2",
    email: "editor@example.invalid",
    role: "user",
    is_active: true,
    created_at: "2026-11-29T10:00:00Z",
  },
];

describe("UserTable", () => {
  it("disables self-edit while allowing other accounts to be edited", () => {
    render(<UserTable items={users} currentUserId="user-1" onEdit={vi.fn()} />);

    const actions = screen.getAllByRole("button", { name: "Edit access" });
    expect(actions[0]).toBeDisabled();
    expect(actions[1]).toBeEnabled();
  });
});
