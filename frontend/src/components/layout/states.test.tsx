import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EmptyState, ErrorState, LoadingState } from "./states";

describe("shared states", () => {
  it("announces loading politely", () => {
    render(<LoadingState label="Checking session" />);
    const status = screen.getByRole("status");
    expect(status).toHaveAttribute("aria-live", "polite");
    expect(screen.getByText("Checking session")).toBeVisible();
  });

  it("renders an empty state with guidance", () => {
    render(<EmptyState title="No documents" description="Upload a PDF to begin." />);
    expect(screen.getByText("No documents")).toBeVisible();
    expect(screen.getByText("Upload a PDF to begin.")).toBeVisible();
  });

  it("alerts on errors without exposing a server message", () => {
    render(<ErrorState description="Please try again." requestId="req-123" />);
    expect(screen.getByRole("alert")).toBeVisible();
    expect(screen.getByText("Reference: req-123")).toBeVisible();
  });
});
