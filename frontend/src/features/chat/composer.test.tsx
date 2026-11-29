import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Composer } from "./composer";

describe("Composer", () => {
  it("validates before submitting and trims the question", async () => {
    const onSubmit = vi.fn();
    render(<Composer streaming={false} onSubmit={onSubmit} onStop={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "Send question" }));
    expect(await screen.findByText("Enter a question")).toBeVisible();

    const textarea = screen.getByLabelText("Question");
    fireEvent.change(textarea, { target: { value: "  What is indexed?  " } });
    fireEvent.click(screen.getByRole("button", { name: "Send question" }));

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith("What is indexed?");
    });
  });

  it("submits on Enter without Shift and allows Shift+Enter", async () => {
    const onSubmit = vi.fn();
    render(<Composer streaming={false} onSubmit={onSubmit} onStop={vi.fn()} />);
    const textarea = screen.getByLabelText("Question");

    fireEvent.change(textarea, { target: { value: "First line" } });
    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: true });
    expect(onSubmit).not.toHaveBeenCalled();

    fireEvent.keyDown(textarea, { key: "Enter" });
    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith("First line");
    });
  });

  it("offers stop while streaming", () => {
    const onStop = vi.fn();
    render(<Composer streaming onSubmit={vi.fn()} onStop={onStop} />);

    expect(screen.getByRole("button", { name: "Generating…" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Stop answer" }));
    expect(onStop).toHaveBeenCalledOnce();
  });
});
