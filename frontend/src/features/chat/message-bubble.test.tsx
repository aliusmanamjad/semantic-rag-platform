import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ChatMessageView } from "./types";
import { MessageBubble } from "./message-bubble";

const assistant: ChatMessageView = {
  id: "assistant-1",
  role: "assistant",
  content: "Grounded answer",
  sources: [
    {
      document_name: "manual.pdf",
      page: 2,
      chunk_id: "chunk-1",
      score: 0.82,
    },
  ],
  status: "complete",
  evidenceLevel: "GROUNDED",
  createdAt: "2026-11-28T10:00:00Z",
};

describe("MessageBubble", () => {
  beforeEach(() => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
    });
  });

  it("shows evidence and citation chips", () => {
    render(<MessageBubble message={assistant} />);

    expect(screen.getByText("Grounded")).toBeVisible();
    expect(screen.getByLabelText("Source: manual.pdf, page 2")).toBeVisible();
    expect(screen.getByText("manual.pdf · p. 2")).toBeVisible();
  });

  it("copies a completed answer", async () => {
    render(<MessageBubble message={assistant} />);

    fireEvent.click(screen.getByRole("button", { name: "Copy answer" }));

    await waitFor(() => {
      expect(navigator.clipboard.writeText).toHaveBeenCalledWith("Grounded answer");
    });
    expect(screen.getByRole("button", { name: "Copied" })).toBeVisible();
  });

  it("reports clipboard failures", async () => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: vi.fn().mockRejectedValue(new Error("denied")) },
    });
    render(<MessageBubble message={assistant} />);

    fireEvent.click(screen.getByRole("button", { name: "Copy answer" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Copy unavailable");
  });

  it("marks a stopped answer as incomplete", () => {
    render(
      <MessageBubble message={{ ...assistant, status: "incomplete", evidenceLevel: undefined }} />,
    );
    expect(screen.getByText("Incomplete answer")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Copy answer" })).not.toBeInTheDocument();
  });
});
