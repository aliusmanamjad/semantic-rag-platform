import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { KnowledgeBase } from "@/lib/api/types";
import { KnowledgeBaseTable } from "./knowledge-base-table";

const items: KnowledgeBase[] = [
  {
    id: "kb-1",
    name: "Product manuals",
    description: "Manuals for the team",
    access_level: "authenticated",
    document_count: 3,
    created_at: "2026-12-25T00:00:00Z",
  },
];

describe("KnowledgeBaseTable", () => {
  it("links each knowledge base to its filtered document library", () => {
    render(<KnowledgeBaseTable items={items} onEdit={vi.fn()} onDelete={vi.fn()} />);

    expect(screen.getByRole("link", { name: "Product manuals" })).toHaveAttribute(
      "href",
      "/admin/documents?kb_id=kb-1",
    );
    expect(screen.getByRole("link", { name: "View documents in Product manuals" })).toHaveAttribute(
      "href",
      "/admin/documents?kb_id=kb-1",
    );
  });
});
