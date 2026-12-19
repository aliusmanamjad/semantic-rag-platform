import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ChatSummary } from "@/lib/api/types";
import { ChatTable } from "./chat-table";

const item: ChatSummary = {
  id: "00000000-0000-4000-8000-000000000060",
  title: "NOC question",
  owner_email: "citizen@example.com",
  public_session_id: null,
  message_count: 2,
  last_message_at: "2026-12-15T00:00:00Z",
  created_at: "2026-12-15T00:00:00Z",
};

describe("ChatTable", () => {
  it("hands the selected conversation to the review action", () => {
    const onReview = vi.fn();
    render(<ChatTable items={[item]} onReview={onReview} />);

    expect(screen.getByText("NOC question")).toBeInTheDocument();
    expect(screen.getByText("citizen@example.com")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Review" }));
    expect(onReview).toHaveBeenCalledWith(item.id);
  });

  it("labels public sessions without an owner", () => {
    render(<ChatTable items={[{ ...item, owner_email: null }]} onReview={vi.fn()} />);

    expect(screen.getByText("Public session")).toBeInTheDocument();
  });
});
