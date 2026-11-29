import { describe, expect, it } from "vitest";
import { messageToView } from "./view-mappers";

describe("chat view mapping", () => {
  it("maps persisted messages without losing sources", () => {
    const view = messageToView({
      id: "m1",
      role: "assistant",
      content: "Answer",
      sources: [{ document_name: "manual.pdf", page: 3, chunk_id: "c1", score: 0.7 }],
      status: "complete",
      created_at: "2026-11-28T10:00:00Z",
    });
    expect(view).toMatchObject({ id: "m1", status: "complete" });
    expect(view.sources).toHaveLength(1);
  });
});
