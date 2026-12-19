import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { KnowledgeBase, WebCaptureSummary } from "@/lib/api/types";
import { WebCaptureCard } from "./web-capture-card";

const state = vi.hoisted(() => ({
  summary: undefined as WebCaptureSummary | undefined,
  isLoading: false,
  error: null as string | null,
  ingest: vi.fn(async () => undefined),
  refresh: vi.fn(async () => undefined),
  ingesting: false,
  lastResult: undefined as
    { pages_queued: number; documents_queued: number; skipped: number } | undefined,
  ingestError: null as string | null,
}));

vi.mock("./use-web-captures", () => ({
  useWebCaptures: () => state,
}));

const knowledgeBases = [
  {
    id: "kb-1",
    name: "Public website",
    description: null,
    access_level: "public",
    document_count: 68,
    created_at: "2026-12-10T00:00:00Z",
  },
] as KnowledgeBase[];

const summary: WebCaptureSummary = {
  available: true,
  base: "https://lda.gop.pk",
  fetched_at: "2026-12-10T00:00:00Z",
  page_count: 30,
  document_count: 39,
  documents: [
    {
      filename: "NOC.pdf",
      heading: "One Window Application Forms",
      status: 200,
      bytes: 376390,
      document_id: "11111111-2222-3333-4444-555555555555",
      document_status: "INDEXED",
    },
    {
      filename: "UNPROCESSED.pdf",
      heading: "Tenders",
      status: 200,
      bytes: 1024,
    },
  ],
};

describe("WebCaptureCard", () => {
  it("shows the capture, lists files and queues the corpus", async () => {
    state.summary = summary;
    state.isLoading = false;
    state.error = null;
    render(<WebCaptureCard knowledgeBases={knowledgeBases} />);

    expect(screen.getByText("https://lda.gop.pk")).toBeInTheDocument();
    expect(screen.getByText("30")).toBeInTheDocument();
    expect(screen.getByText("39")).toBeInTheDocument();
    expect(screen.getByText("One Window Application Forms")).toBeInTheDocument();
    expect(screen.getByText("Indexed")).toBeInTheDocument();
    expect(screen.getByText("Not in library")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /open noc\.pdf/i })).toHaveAttribute(
      "href",
      "/admin/documents/11111111-2222-3333-4444-555555555555",
    );

    fireEvent.click(screen.getByRole("button", { name: /add corpus to library/i }));
    await waitFor(() => expect(state.ingest).toHaveBeenCalledWith("kb-1"));
  });

  it("shows the capture without an ingest control in read-only mode", () => {
    state.summary = summary;
    state.isLoading = false;
    state.error = null;
    render(<WebCaptureCard knowledgeBases={knowledgeBases} readOnly />);

    expect(screen.getByText("https://lda.gop.pk")).toBeInTheDocument();
    expect(screen.getByText("One Window Application Forms")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /add corpus to library/i }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Add to knowledge base")).toBeNull();
  });

  it("explains how to create a capture when none exists", () => {
    state.summary = { available: false, page_count: 0, document_count: 0, documents: [] };
    state.isLoading = false;
    state.error = null;
    render(<WebCaptureCard knowledgeBases={knowledgeBases} />);

    expect(screen.getByText("No website capture found")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /add corpus to library/i }),
    ).not.toBeInTheDocument();
  });
});
