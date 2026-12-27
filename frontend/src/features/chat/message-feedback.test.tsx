import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { recordFeedback, recordPublicFeedback } from "@/lib/api/mutations";
import { MessageFeedback } from "./message-feedback";

vi.mock("@/lib/api/mutations", () => ({
  recordFeedback: vi.fn(async () => ({})),
  recordPublicFeedback: vi.fn(async () => ({})),
}));

const baseProps = {
  messageRef: "msg-1",
  question: "What are the One Window timings?",
  answer: "9:00 to 18:00 [1].",
};

describe("MessageFeedback", () => {
  it("records an authenticated verdict with a comment", async () => {
    render(<MessageFeedback mode="authenticated" {...baseProps} />);

    fireEvent.click(screen.getByRole("button", { name: "Approve this answer" }));
    fireEvent.change(screen.getByLabelText(/feedback comment/i), {
      target: { value: "Looks right" },
    });
    fireEvent.click(screen.getByRole("button", { name: /save feedback/i }));

    await waitFor(() =>
      expect(recordFeedback).toHaveBeenCalledWith({
        message_ref: "msg-1",
        question: baseProps.question,
        answer: baseProps.answer,
        verdict: "approved",
        comment: "Looks right",
      }),
    );
    expect(recordPublicFeedback).not.toHaveBeenCalled();
    expect(screen.getByRole("status")).toHaveTextContent(/thanks/i);
  });

  it("uses the public endpoint in public mode", async () => {
    render(<MessageFeedback mode="public" {...baseProps} />);

    fireEvent.click(screen.getByRole("button", { name: "Disapprove this answer" }));
    fireEvent.click(screen.getByRole("button", { name: /save feedback/i }));

    await waitFor(() =>
      expect(recordPublicFeedback).toHaveBeenCalledWith(
        expect.objectContaining({ verdict: "disapproved", comment: null }),
      ),
    );
  });

  it("renders nothing without a question", () => {
    render(<MessageFeedback mode="authenticated" {...baseProps} question="" />);

    expect(screen.queryByText(/was this answer helpful/i)).toBeNull();
  });
});
