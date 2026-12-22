import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MessageBubble } from "./message-bubble";
import type { ChatMessageView } from "./types";

const CHUNK = "11111111-2222-3333-4444-555555555555";

function message(overrides: Partial<ChatMessageView> = {}): ChatMessageView {
  return {
    id: "m1",
    role: "assistant",
    content: `The plot fee is 500 [${CHUNK}].`,
    sources: [],
    status: "complete",
    createdAt: "2026-12-22T00:00:00Z",
    ...overrides,
  };
}

describe("MessageBubble", () => {
  it("numbers citations and hides raw chunk ids from assistant prose", () => {
    render(<MessageBubble message={message()} />);

    expect(screen.getByText("The plot fee is 500 [1].")).toBeInTheDocument();
    expect(screen.getByText("[1] Source 11111111")).toBeInTheDocument();
    expect(screen.queryByText(new RegExp(CHUNK))).toBeNull();
  });

  it("keeps user text untouched", () => {
    render(
      <MessageBubble message={message({ role: "user", content: `Look at [${CHUNK}] please` })} />,
    );

    expect(screen.getByText(`Look at [${CHUNK}] please`)).toBeInTheDocument();
  });
});
