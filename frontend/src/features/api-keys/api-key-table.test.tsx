import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ApiClient } from "@/lib/api/types";
import { ApiKeyTable } from "./api-key-table";

const clients: ApiClient[] = [
  {
    id: "client-1",
    name: "Analytics service",
    kb_ids: ["kb-1"],
    created_at: "2026-11-29T10:00:00Z",
  },
  {
    id: "client-2",
    name: "Retired integration",
    kb_ids: ["kb-1"],
    created_at: "2026-11-20T10:00:00Z",
    revoked_at: "2026-11-25T10:00:00Z",
  },
];

describe("ApiKeyTable", () => {
  it("resolves knowledge-base names, marks revoked keys and disables revoking them", () => {
    render(
      <ApiKeyTable
        items={clients}
        kbNames={new Map([["kb-1", "Product manuals"]])}
        mutating={false}
        onRevoke={vi.fn()}
      />,
    );

    expect(screen.getAllByText("Product manuals")).toHaveLength(2);
    expect(screen.getByText("Active")).toBeInTheDocument();
    expect(screen.getByText("Revoked")).toBeInTheDocument();

    const actions = screen.getAllByRole("button", { name: "Revoke" });
    expect(actions[0]).toBeEnabled();
    expect(actions[1]).toBeDisabled();
  });
});
