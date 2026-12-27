import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { EmbeddingChunkConfig } from "./embedding-chunk-config";

const state = vi.hoisted(() => ({
  config: {
    embedding_model: "intfloat/multilingual-e5-small",
    embedding_dim: 384,
    chunking_strategy: "recursive_character",
    chunk_size_chars: 1000,
    chunk_overlap_chars: 150,
    chunk_separators: ["\n\n", "\n", ". ", " "],
    retrieval_top_k: 5,
    retrieval_min_score: 0.83,
    keyword_search_enabled: true,
    rerank_enabled: false,
    llm_provider: "openai_compatible",
    llm_model: "qwen3:8b",
  },
  stats: {
    chunks: 12,
    embeddings: 12,
  },
}));

vi.mock("@/lib/api/queries", () => ({
  apiQueries: {
    pipelineConfig: () => ({
      queryKey: ["admin", "config"],
      queryFn: async () => state.config,
    }),
    adminStats: () => ({
      queryKey: ["admin", "stats"],
      queryFn: async () => state.stats,
    }),
  },
}));

vi.mock("@/features/admin/document-chunk-explorer", () => ({
  DocumentChunkExplorer: () => <div>Chunk explorer</div>,
}));

function renderConfig() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
  return render(<EmbeddingChunkConfig />, { wrapper });
}

describe("EmbeddingChunkConfig", () => {
  it("shows the implemented chunking policy and retrieval settings as read-only info", async () => {
    renderConfig();

    expect(await screen.findByRole("heading", { name: "Chunking policy" })).toBeInTheDocument();
    expect(screen.getByText("Recursive character splitting (page-aware)")).toBeInTheDocument();
    expect(screen.getByText("1,000 characters")).toBeInTheDocument();
    expect(screen.getByText("150 characters")).toBeInTheDocument();
    expect(screen.getByText("Paragraph break")).toBeInTheDocument();
    expect(screen.getByText("Line break")).toBeInTheDocument();
    expect(screen.getByText("Sentence end")).toBeInTheDocument();
    expect(screen.getByText("Space")).toBeInTheDocument();
    expect(screen.getByText("Chunks retrieved")).toBeInTheDocument();
    expect(screen.getByText("0.83")).toBeInTheDocument();
    expect(screen.getByText("Enabled (fused with dense results)")).toBeInTheDocument();
    expect(screen.getByText("Disabled")).toBeInTheDocument();
    expect(screen.getByText("Chunk explorer")).toBeInTheDocument();

    expect(screen.queryByRole("spinbutton")).toBeNull();
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(screen.queryByRole("button", { name: /save configuration/i })).toBeNull();
  });
});
