import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { LlmModelManager } from "./llm-model-manager";

const state = vi.hoisted(() => ({
  registry: {
    models: [
      {
        id: "m1",
        label: "Local qwen",
        kind: "local" as const,
        base_url: "http://localhost:11434/v1",
        model: "qwen3.5:9b-q4_k_m",
        has_api_key: false,
        created_at: "2026-12-18T00:00:00Z",
        updated_at: "2026-12-18T00:00:00Z",
      },
      {
        id: "m2",
        label: "Cloud endpoint",
        kind: "cloud" as const,
        base_url: "https://api.groq.com/openai/v1",
        model: "openai/gpt-oss-20b",
        has_api_key: true,
        created_at: "2026-12-18T00:00:00Z",
        updated_at: "2026-12-18T00:00:00Z",
      },
    ],
    assignments: [
      { id: "a1", llm_model_id: "m1", role: "user" as const, kb_id: "kb-1", is_active: true },
    ],
    isLoading: false,
    error: null as string | null,
    message: null as string | null,
    mutating: false,
    refresh: vi.fn(async () => undefined),
    create: vi.fn(async () => undefined),
    update: vi.fn(async () => undefined),
    remove: vi.fn(async () => undefined),
    assign: vi.fn(async () => undefined),
    unassign: vi.fn(async () => undefined),
  },
  knowledgeBases: {
    items: [
      {
        id: "kb-1",
        name: "Inbox",
        description: null,
        access_level: "private",
        document_count: 1,
        created_at: "2026-12-18T00:00:00Z",
      },
    ],
  },
}));

vi.mock("./use-llm-models", () => ({
  useLlmModels: () => state.registry,
}));

vi.mock("@/features/knowledge-bases/use-knowledge-bases", () => ({
  useKnowledgeBases: () => state.knowledgeBases,
}));

describe("LlmModelManager", () => {
  it("lists models with kind and key indicators and shows assignments", () => {
    render(<LlmModelManager />);

    expect(screen.getAllByText("Local qwen").length).toBeGreaterThan(0);
    expect(screen.getByText("Cloud endpoint")).toBeInTheDocument();
    expect(screen.getByText("key stored")).toBeInTheDocument();
    expect(screen.getByText("Inbox")).toBeInTheDocument();
  });

  it("opens the add-model dialog and shows the kind selector", () => {
    render(<LlmModelManager />);

    fireEvent.click(screen.getByRole("button", { name: /add model/i }));

    expect(screen.getByText("Where does the model run?")).toBeInTheDocument();
    expect(screen.getByLabelText("Model name")).toBeInTheDocument();
    expect(screen.queryByLabelText("API key")).toBeNull();
  });

  it("removes an assignment", () => {
    render(<LlmModelManager />);

    fireEvent.click(screen.getByRole("button", { name: /remove/i }));

    expect(state.registry.unassign).toHaveBeenCalledWith("a1");
  });
});
