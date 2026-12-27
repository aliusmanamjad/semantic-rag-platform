import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DocumentChunkExplorer } from "./document-chunk-explorer";

const state = vi.hoisted(() => ({
  documents: {
    items: [
      { id: "doc-1", title: "Alpha regulations", filename: "alpha.pdf", status: "INDEXED" },
      { id: "doc-2", title: "Beta rules", filename: "beta.pdf", status: "CHUNKING" },
    ],
    total: 2,
    limit: 10,
    offset: 0,
    isLoading: false,
    error: null as string | null,
    refresh: vi.fn(async () => undefined),
  },
  chunks: {
    page: {
      items: [
        {
          id: "chunk-1",
          seq: 0,
          text: "Chunk body text",
          page_start: 1,
          page_end: 2,
        },
      ],
      total: 1,
      limit: 10,
      offset: 0,
      summary: {
        total: 1,
        total_chars: 15,
        average_chars: 15,
        min_chars: 15,
        max_chars: 15,
        page_start: 1 as number | null,
        page_end: 2 as number | null,
      },
    },
    isLoading: false,
    error: null as string | null,
    refresh: vi.fn(async () => undefined),
  },
  requestedDocumentId: null as string | null,
}));

vi.mock("@/features/documents/use-documents", () => ({
  useDocuments: () => state.documents,
}));

vi.mock("./use-document-chunks", () => ({
  useDocumentChunks: (documentId: string | null) => {
    state.requestedDocumentId = documentId;
    return state.chunks;
  },
}));

describe("DocumentChunkExplorer", () => {
  it("lists documents with their status", () => {
    render(<DocumentChunkExplorer />);

    expect(screen.getByText("Alpha regulations")).toBeInTheDocument();
    expect(screen.getByText("Beta rules")).toBeInTheDocument();
    expect(screen.getByText("Indexed")).toBeInTheDocument();
    expect(screen.getByText("Chunking")).toBeInTheDocument();
    expect(
      screen.getByText("Select a document on the left to see its chunks."),
    ).toBeInTheDocument();
  });

  it("loads and shows the chunks of a clicked document, then hides them", () => {
    render(<DocumentChunkExplorer />);

    fireEvent.click(screen.getByRole("button", { name: /alpha regulations/i }));
    expect(state.requestedDocumentId).toBe("doc-1");
    expect(screen.getByText("#0")).toBeInTheDocument();
    expect(screen.getByText("pages 1-2")).toBeInTheDocument();
    expect(screen.getByText("1 chunk")).toBeInTheDocument();
    expect(screen.getAllByText("15 chars").length).toBeGreaterThan(0);
    expect(screen.getByText("1-2")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /alpha regulations/i }));
    expect(state.requestedDocumentId).toBeNull();
    expect(screen.queryByText("#0")).toBeNull();
  });

  it("shows an empty chunk state for a document without chunks", () => {
    state.chunks.page = {
      items: [],
      total: 0,
      limit: 10,
      offset: 0,
      summary: {
        total: 0,
        total_chars: 0,
        average_chars: 0,
        min_chars: 0,
        max_chars: 0,
        page_start: null,
        page_end: null,
      },
    };
    render(<DocumentChunkExplorer />);

    fireEvent.click(screen.getByRole("button", { name: /beta rules/i }));
    expect(screen.getByText(/has no chunks stored yet/i)).toBeInTheDocument();
  });
});
