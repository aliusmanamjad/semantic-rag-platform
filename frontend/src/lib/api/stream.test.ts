import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./client";
import { ragStreamEventSchema } from "./schemas";
import { frameData, splitSseFrames, streamSse } from "./stream";
import type { RagStreamEvent } from "./types";

const source = {
  document_name: "manual.pdf",
  page: 2,
  chunk_id: "00000000-0000-4000-8000-000000000070",
  score: 0.82,
};

function sseResponse(payloads: string[]): Response {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      const encoder = new TextEncoder();
      for (const payload of payloads) {
        controller.enqueue(encoder.encode(`data: ${payload}\n\n`));
      }
      controller.close();
    },
  });
  return new Response(body, { status: 200, headers: { "Content-Type": "text/event-stream" } });
}

function stubFetch(response: Response): void {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response));
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("SSE framing", () => {
  it("splits complete frames and keeps the partial remainder", () => {
    const result = splitSseFrames('data: {"type":"token"}\r\n\r\npartial');
    expect(result.frames).toEqual(['data: {"type":"token"}']);
    expect(result.remainder).toBe("partial");
  });

  it("extracts data lines only", () => {
    expect(frameData('event: message\ndata: {"type":"token"}')).toBe('{"type":"token"}');
    expect(frameData("event: ping")).toBeNull();
  });
});

describe("streamSse", () => {
  it("validates and emits every wire event", async () => {
    stubFetch(
      sseResponse([
        JSON.stringify({ type: "token", delta: "Grounded " }),
        JSON.stringify({ type: "sources", sources: [source] }),
        JSON.stringify({
          type: "done",
          answer: {
            answer: "Grounded answer",
            sources: [source],
            evidence_level: "GROUNDED",
            confidence: "HIGH",
            retrieval_meta: { top_k: 5, mock: true },
          },
        }),
        JSON.stringify({ type: "error", code: "LATE_ERROR", message: "ignored" }),
      ]),
    );
    const events: RagStreamEvent[] = [];

    await streamSse<RagStreamEvent>("/api/v1/rag/chat", {
      body: { question: "q" },
      schema: ragStreamEventSchema,
      onEvent: (event) => events.push(event),
    });

    expect(events.map((event) => event.type)).toEqual(["token", "sources", "done", "error"]);
    expect(events[2]).toMatchObject({
      answer: { evidence_level: "GROUNDED", confidence: "HIGH" },
    });
  });

  it("rejects malformed JSON with a typed error", async () => {
    stubFetch(sseResponse(["not-json"]));
    await expect(
      streamSse("/api/v1/rag/chat", { body: { question: "q" }, onEvent: () => undefined }),
    ).rejects.toMatchObject({ name: "ApiError", code: "INVALID_STREAM_EVENT" });
  });

  it("rejects schema-invalid payloads", async () => {
    stubFetch(sseResponse([JSON.stringify({ type: "done", answer: { answer: "hi" } })]));
    await expect(
      streamSse("/api/v1/rag/chat", {
        body: { question: "q" },
        schema: ragStreamEventSchema,
        onEvent: () => undefined,
      }),
    ).rejects.toBeInstanceOf(ApiError);
  });

  it("stops after a terminal event", async () => {
    stubFetch(
      sseResponse([
        JSON.stringify({ type: "token", delta: "first" }),
        JSON.stringify({
          type: "done",
          answer: {
            answer: "first",
            sources: [],
            evidence_level: "NO_EVIDENCE",
            confidence: "LOW",
          },
        }),
        JSON.stringify({ type: "token", delta: "should-not-arrive" }),
      ]),
    );
    const events: RagStreamEvent[] = [];

    await streamSse<RagStreamEvent>("/api/v1/rag/chat", {
      body: { question: "q" },
      schema: ragStreamEventSchema,
      isTerminal: (event) => event.type === "done" || event.type === "error",
      onEvent: (event) => events.push(event),
    });

    expect(events).toHaveLength(2);
  });

  it("refreshes and retries an unauthorized stream once", async () => {
    const unauthorized = new Response(
      JSON.stringify({ error: { code: "UNAUTHORIZED", message: "Expired", request_id: "r1" } }),
      { status: 401 },
    );
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(unauthorized)
      .mockResolvedValueOnce(new Response(JSON.stringify({ id: "user-1" }), { status: 200 }))
      .mockResolvedValueOnce(
        sseResponse([JSON.stringify({ type: "token", delta: "after refresh" })]),
      );
    vi.stubGlobal("fetch", fetchMock);
    const events: RagStreamEvent[] = [];

    await streamSse<RagStreamEvent>("/api/v1/rag/chat", {
      body: { question: "q" },
      schema: ragStreamEventSchema,
      onEvent: (event) => events.push(event),
    });

    expect(events.map((event) => event.type)).toEqual(["token"]);
    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
      "/api/v1/rag/chat",
      "/api/v1/auth/refresh",
      "/api/v1/rag/chat",
    ]);
  });

  it("emits a final frame with no trailing blank line", async () => {
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(new TextEncoder().encode('data: {"type":"token","delta":"last"}'));
        controller.close();
      },
    });
    stubFetch(new Response(body, { status: 200 }));
    const events: RagStreamEvent[] = [];

    await streamSse<RagStreamEvent>("/api/v1/rag/chat", {
      body: { question: "q" },
      schema: ragStreamEventSchema,
      onEvent: (event) => events.push(event),
    });

    expect(events).toEqual([{ type: "token", delta: "last" }]);
  });

  it("propagates abort without wrapping it", async () => {
    const controller = new AbortController();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((_input: unknown, init: RequestInit) => {
        const activeSignal = init.signal ?? undefined;
        const body = new ReadableStream<Uint8Array>({
          start(streamController) {
            activeSignal?.addEventListener("abort", () => {
              streamController.error(new DOMException("Aborted", "AbortError"));
            });
          },
        });
        return Promise.resolve(new Response(body, { status: 200 }));
      }),
    );

    const promise = streamSse("/api/v1/rag/chat", {
      body: { question: "q" },
      signal: controller.signal,
      onEvent: () => undefined,
    });
    controller.abort();

    await expect(promise).rejects.toMatchObject({ name: "AbortError" });
  });
});
