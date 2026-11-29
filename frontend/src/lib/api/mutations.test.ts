import { afterEach, describe, expect, it, vi } from "vitest";
import {
  archiveDocument,
  createKnowledgeBase,
  decideDuplicate,
  deleteKnowledgeBase,
  restoreDocument,
  updateKnowledgeBase,
  uploadDocument,
} from "./mutations";

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("admin mutations", () => {
  it("creates, updates, and deletes a knowledge base", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ id: "kb-1", name: "Manuals" }, 201))
      .mockResolvedValueOnce(jsonResponse({ id: "kb-1", name: "Guides" }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      createKnowledgeBase({ name: "Manuals", description: null, access_level: "private" }),
    ).resolves.toMatchObject({ id: "kb-1" });
    await expect(
      updateKnowledgeBase("kb-1", {
        name: "Guides",
        description: null,
        access_level: "public",
      }),
    ).resolves.toMatchObject({ name: "Guides" });
    await expect(deleteKnowledgeBase("kb-1")).resolves.toBeUndefined();

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/knowledge-bases");
    expect(fetchMock.mock.calls[1]?.[0]).toBe("/api/v1/knowledge-bases/kb-1");
    expect((fetchMock.mock.calls[1]?.[1] as RequestInit).method).toBe("PATCH");
    expect((fetchMock.mock.calls[2]?.[1] as RequestInit).method).toBe("DELETE");
  });

  it("uploads a PDF as multipart data and keeps the 202 body", async () => {
    const accepted = { id: "doc-1", status: "VALIDATING" };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(accepted, 202));
    vi.stubGlobal("fetch", fetchMock);
    const file = new File(["%PDF"], "manual.pdf", { type: "application/pdf" });

    await expect(uploadDocument(file, "kb-1")).resolves.toEqual(accepted);
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect((init.headers as Headers).has("Content-Type")).toBe(false);
    expect((init.body as FormData).get("kb_id")).toBe("kb-1");
    expect((init.body as FormData).get("file")).toBe(file);
  });

  it("archives and restores a document", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ id: "doc-1", archived_at: "2026-11-29T10:00:00Z" }))
      .mockResolvedValueOnce(jsonResponse({ id: "doc-1", archived_at: null }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(archiveDocument("doc-1")).resolves.toMatchObject({
      archived_at: "2026-11-29T10:00:00Z",
    });
    await expect(restoreDocument("doc-1")).resolves.toMatchObject({ archived_at: null });

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/documents/doc-1");
    expect((fetchMock.mock.calls[0]?.[1] as RequestInit).method).toBe("DELETE");
    expect(fetchMock.mock.calls[1]?.[0]).toBe("/api/v1/documents/doc-1/restore");
    expect((fetchMock.mock.calls[1]?.[1] as RequestInit).method).toBe("POST");
  });

  it("posts a duplicate decision with its optional note", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ id: "dup-1", status: "APPROVED" }));
    vi.stubGlobal("fetch", fetchMock);

    await decideDuplicate("dup-1", { outcome: "APPROVED", note: "Same content" });

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/duplicates/dup-1/decision");
    expect((fetchMock.mock.calls[0]?.[1] as RequestInit).body).toBe(
      JSON.stringify({ outcome: "APPROVED", note: "Same content" }),
    );
  });
});
