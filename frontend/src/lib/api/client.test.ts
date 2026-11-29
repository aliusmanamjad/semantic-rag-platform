import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch, apiPath, withQuery } from "./client";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("apiFetch", () => {
  it("uses same-origin credentials and a JSON content type", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      apiFetch<{ ok: boolean }>("/api/v1/auth/login", {
        method: "POST",
        body: { email: "a@example.invalid", password: "secret" },
      }),
    ).resolves.toEqual({ ok: true });

    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(init.credentials).toBe("same-origin");
    expect((init.headers as Headers).get("Content-Type")).toBe("application/json");
    expect(init.body).toBe(JSON.stringify({ email: "a@example.invalid", password: "secret" }));
  });

  it("maps the uniform error body into ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: { code: "INVALID_CREDENTIALS", message: "Invalid login", request_id: "req-1" },
          }),
          { status: 401, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );

    await expect(apiFetch("/api/v1/auth/login", { method: "POST" })).rejects.toMatchObject({
      name: "ApiError",
      code: "INVALID_CREDENTIALS",
      requestId: "req-1",
      status: 401,
    });
    await expect(apiFetch("/api/v1/auth/login", { method: "POST" })).rejects.toBeInstanceOf(
      ApiError,
    );
  });

  it("refreshes and retries an authorized request once", async () => {
    const unauthorized = new Response(
      JSON.stringify({ error: { code: "UNAUTHORIZED", message: "Expired", request_id: "r1" } }),
      { status: 401 },
    );
    const refreshed = new Response(JSON.stringify({ id: "user-1" }), { status: 200 });
    const retried = new Response(JSON.stringify({ ok: true }), { status: 200 });
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(unauthorized)
      .mockResolvedValueOnce(refreshed)
      .mockResolvedValueOnce(retried);
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch<{ ok: boolean }>("/api/v1/auth/me")).resolves.toEqual({ ok: true });
    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
      "/api/v1/auth/me",
      "/api/v1/auth/refresh",
      "/api/v1/auth/me",
    ]);
  });

  it("surfaces the original 401 when refresh fails", async () => {
    const unauthorizedBody = JSON.stringify({
      error: { code: "UNAUTHORIZED", message: "Expired", request_id: "r2" },
    });
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(unauthorizedBody, { status: 401 }))
      .mockResolvedValueOnce(new Response(unauthorizedBody, { status: 401 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/api/v1/auth/me")).rejects.toMatchObject({
      code: "UNAUTHORIZED",
      status: 401,
    });
    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
      "/api/v1/auth/me",
      "/api/v1/auth/refresh",
    ]);
  });

  it("does not refresh auth credential endpoints", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          error: { code: "UNAUTHORIZED", message: "Bad login", request_id: "r3" },
        }),
        { status: 401 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/api/v1/auth/login", { method: "POST" })).rejects.toBeInstanceOf(
      ApiError,
    );
    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual(["/api/v1/auth/login"]);
  });

  it("returns undefined for empty 204 responses", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    await expect(
      apiFetch<void>("/api/v1/auth/logout", { method: "POST" }),
    ).resolves.toBeUndefined();
  });

  it("does not set a JSON content type for FormData", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);
    const form = new FormData();
    form.set("kb_id", "kb-1");

    await apiFetch<void>("/api/v1/documents", { method: "POST", body: form });

    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect((init.headers as Headers).has("Content-Type")).toBe(false);
    expect(init.body).toBe(form);
  });

  it("maps a request timeout to ApiError", async () => {
    vi.useFakeTimers();
    try {
      vi.stubGlobal(
        "fetch",
        vi.fn().mockImplementation(
          (_path: string, init: RequestInit) =>
            new Promise((_resolve, reject) => {
              const signal = init.signal;
              signal?.addEventListener("abort", () => reject(signal.reason));
            }),
        ),
      );

      const pending = apiFetch("/api/v1/auth/me", { timeoutMs: 10 });
      const assertion = expect(pending).rejects.toMatchObject({
        name: "ApiError",
        code: "TIMEOUT",
        status: 0,
      });
      await vi.advanceTimersByTimeAsync(10);
      await assertion;
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("path helpers", () => {
  it("serializes filters and skips undefined values", () => {
    expect(withQuery("/api/v1/documents", { kb_id: "kb-1", limit: 20, offset: undefined })).toBe(
      "/api/v1/documents?kb_id=kb-1&limit=20",
    );
  });

  it("encodes path parameters", () => {
    expect(apiPath("/api/v1/documents/{doc_id}", { doc_id: "a/b" })).toBe(
      "/api/v1/documents/a%2Fb",
    );
  });
});
