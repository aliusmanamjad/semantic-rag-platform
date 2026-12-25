import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DocumentManager } from "./document-manager";

const state = vi.hoisted(() => ({
  filters: null as Record<string, unknown> | null,
}));

vi.mock("./use-documents", () => ({
  useDocuments: (filters: Record<string, unknown>) => {
    state.filters = filters;
    return {
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
      isLoading: false,
      error: null,
      errorDetails: undefined,
      mutating: false,
      message: null,
      lastUpload: undefined,
      refresh: async () => undefined,
      upload: async () => undefined,
      scan: async () => ({ enqueued: 0 }),
      reprocess: async () => undefined,
      retry: async () => undefined,
      archive: async () => undefined,
      restore: async () => undefined,
      clearMessage: () => undefined,
    };
  },
}));

vi.mock("@/features/knowledge-bases/use-knowledge-bases", () => ({
  useKnowledgeBases: () => ({
    items: [
      {
        id: "kb-1",
        name: "Product manuals",
        description: null,
        access_level: "authenticated",
        document_count: 1,
        created_at: "2026-12-25T00:00:00Z",
      },
    ],
    isLoading: false,
  }),
}));

vi.mock("./web-capture-card", () => ({
  WebCaptureCard: () => null,
}));

beforeEach(() => {
  state.filters = null;
});

describe("DocumentManager", () => {
  it("starts filtered to the knowledge base from the documents link", () => {
    render(<DocumentManager initialKbId="kb-1" />);

    expect(state.filters).toMatchObject({ kb_id: "kb-1", offset: 0 });
    expect(screen.getByText("0 document(s)")).toBeInTheDocument();
  });
});
