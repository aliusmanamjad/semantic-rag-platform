import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Source } from "@/lib/api/types";
import { MessageBubble } from "./message-bubble";
import type { ChatMessageView } from "./types";

const CHUNK = "11111111-2222-3333-4444-555555555555";
const OTHER = "99999999-8888-7777-6666-555555555555";

const sources: Source[] = [
  { document_name: "Building rules", page: 5, chunk_id: CHUNK, score: 0.9 },
  { document_name: "Building rules", page: 2, chunk_id: OTHER, score: 0.8 },
  { document_name: "Other rules", page: 1, chunk_id: OTHER, score: 0.7 },
];

function message(overrides: Partial<ChatMessageView> = {}): ChatMessageView {
  return {
    id: "m1",
    role: "assistant",
    content: `### Fees\n- The plot fee is 500 [${CHUNK}].`,
    sources: [],
    status: "complete",
    createdAt: "2026-12-22T00:00:00Z",
    ...overrides,
  };
}

describe("MessageBubble", () => {
  it("strips raw chunk ids and renders WhatsApp-style markdown", () => {
    render(<MessageBubble message={message()} />);

    expect(screen.getByRole("heading", { level: 4, name: "Fees" })).toBeInTheDocument();
    expect(screen.getByText("The plot fee is 500.")).toBeInTheDocument();
    expect(screen.queryByText(new RegExp(CHUNK))).toBeNull();
    expect(screen.queryByText(/\[\d+\]/)).toBeNull();
  });

  it("groups sources once per document with page numbers", () => {
    render(<MessageBubble message={message({ sources })} />);

    expect(screen.getAllByText("Building rules")).toHaveLength(1);
    expect(screen.getByLabelText("Source: Building rules, pages 2, 5")).toHaveTextContent(
      "Building rules — pp. 2, 5",
    );
    expect(screen.getByLabelText("Source: Other rules, page 1")).toHaveTextContent(
      "Other rules — p. 1",
    );
  });

  it("shows sources even when the answer has no inline citation markers", () => {
    render(
      <MessageBubble
        message={message({
          content: "Mock answer — connect the backend for a grounded response.",
          sources: [{ document_name: "getting-started.pdf", page: 2, chunk_id: CHUNK, score: 0.8 }],
        })}
      />,
    );

    expect(screen.getByLabelText("Source: getting-started.pdf, page 2")).toBeInTheDocument();
  });

  it("keeps user text untouched", () => {
    render(
      <MessageBubble message={message({ role: "user", content: `Look at [${CHUNK}] please` })} />,
    );

    expect(screen.getByText(`Look at [${CHUNK}] please`)).toBeInTheDocument();
  });

  it("shows a color-coded confidence badge beside the evidence level", () => {
    const { rerender } = render(
      <MessageBubble
        message={message({ evidenceLevel: "GROUNDED", confidence: "HIGH" })}
        feedbackMode="public"
      />,
    );
    expect(screen.getByText("Confidence: High")).toHaveClass("bg-success");
    expect(screen.getByText("Grounded")).toBeInTheDocument();

    rerender(
      <MessageBubble
        message={message({ evidenceLevel: "UNCERTAIN", confidence: "MEDIUM" })}
        feedbackMode="public"
      />,
    );
    expect(screen.getByText("Confidence: Medium")).toHaveClass("bg-warning");
    expect(screen.getByText("Uncertain")).toBeInTheDocument();

    rerender(
      <MessageBubble
        message={message({ evidenceLevel: "NO_EVIDENCE", confidence: "LOW" })}
        feedbackMode="public"
      />,
    );
    expect(screen.getByText("Confidence: Low")).toHaveClass("bg-destructive");
    expect(screen.getByText("No evidence")).toBeInTheDocument();
  });
});
