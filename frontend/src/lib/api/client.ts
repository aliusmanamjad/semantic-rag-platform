import type { z } from "zod";
import type { paths } from "./generated";
import { errorResponseSchema } from "./schemas";

export type ApiPath = keyof paths & string;
export type ApiRequestPath = ApiPath | `${ApiPath}?${string}`;

export function withQuery(
  path: ApiRequestPath,
  filters: Record<string, string | number | boolean | undefined>,
): ApiRequestPath {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined) params.set(key, String(value));
  }
  const query = params.toString();
  return query ? (`${path}?${query}` as ApiRequestPath) : path;
}

export function apiPath(template: ApiPath, params: Record<string, string>): ApiRequestPath {
  let path: string = template;
  for (const [key, value] of Object.entries(params)) {
    path = path.replace(`{${key}}`, encodeURIComponent(value));
  }
  return path as ApiRequestPath;
}

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly requestId: string;

  constructor(code: string, message: string, status: number, requestId = "") {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.requestId = requestId;
  }
}

const DEFAULT_API_TIMEOUT_MS = 30_000;

interface ApiFetchOptions<T> extends Omit<RequestInit, "body"> {
  body?: unknown;
  schema?: z.ZodType<T>;
  timeoutMs?: number;
  skipRefresh?: boolean;
}

interface TimeoutHandle {
  signal: AbortSignal;
  clear: () => void;
}

function withTimeout(signal: AbortSignal | null | undefined, timeoutMs: number): TimeoutHandle {
  const controller = new AbortController();
  const forwardAbort = () => controller.abort(signal?.reason);

  if (signal?.aborted) controller.abort(signal.reason);
  else signal?.addEventListener("abort", forwardAbort, { once: true });

  const timer =
    timeoutMs > 0
      ? setTimeout(
          () => controller.abort(new DOMException("Request timed out", "TimeoutError")),
          timeoutMs,
        )
      : null;
  return {
    signal: controller.signal,
    clear: () => {
      if (timer !== null) clearTimeout(timer);
      signal?.removeEventListener("abort", forwardAbort);
    },
  };
}

function buildRequestInit(body: unknown, init: Omit<RequestInit, "body">): RequestInit {
  const headers = new Headers(init.headers);
  const isForm = typeof FormData !== "undefined" && body instanceof FormData;
  if (body !== undefined && !isForm && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  return {
    ...init,
    headers,
    credentials: "same-origin",
    body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
  };
}

async function toApiError(response: Response): Promise<ApiError> {
  const payload: unknown = await response.json().catch(() => null);
  const parsed = errorResponseSchema.safeParse(payload);
  if (parsed.success) {
    const { code, message, request_id } = parsed.data.error;
    return new ApiError(code, message, response.status, request_id);
  }
  return new ApiError("REQUEST_FAILED", "Request failed. Please try again.", response.status);
}

const REFRESH_PATH = "/api/v1/auth/refresh";
const NO_REFRESH_PATHS = new Set<string>([
  REFRESH_PATH,
  "/api/v1/auth/login",
  "/api/v1/auth/register",
  "/api/v1/auth/logout",
]);
let pendingRefresh: Promise<void> | null = null;

export function canRefreshPath(path: string): boolean {
  const pathname = path.split("?", 1)[0] ?? "";
  return !pathname.startsWith("/api/v1/public/") && !NO_REFRESH_PATHS.has(pathname);
}

export function refreshAccessToken(): Promise<void> {
  pendingRefresh ??= apiFetch<void>(REFRESH_PATH, { method: "POST", skipRefresh: true })
    .then(() => undefined)
    .finally(() => {
      pendingRefresh = null;
    });
  return pendingRefresh;
}

async function requestOnce<T>(
  path: ApiRequestPath,
  init: Omit<ApiFetchOptions<T>, "schema" | "timeoutMs" | "skipRefresh">,
  signal: AbortSignal,
): Promise<Response> {
  return fetch(path, buildRequestInit(init.body, { ...init, signal }));
}

async function parseResponse<T>(response: Response, schema?: z.ZodType<T>): Promise<T> {
  if (!response.ok) throw await toApiError(response);
  if (response.status === 204) return undefined as T;
  const payload: unknown = await response.json();
  if (!schema) return payload as T;
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError("INVALID_RESPONSE", "Unexpected API response", response.status);
  }
  return parsed.data;
}

export async function apiFetch<T>(
  path: ApiRequestPath,
  options: ApiFetchOptions<T> = {},
): Promise<T> {
  const { schema, timeoutMs = DEFAULT_API_TIMEOUT_MS, skipRefresh = false, ...init } = options;
  const timeout = withTimeout(init.signal, timeoutMs);
  try {
    let response = await requestOnce(path, init, timeout.signal);
    if (response.status === 401 && canRefreshPath(path) && !skipRefresh) {
      let refreshed = false;
      try {
        await refreshAccessToken();
        refreshed = true;
      } catch {
        refreshed = false;
      }
      if (refreshed) response = await requestOnce(path, init, timeout.signal);
    }
    return await parseResponse<T>(response, schema);
  } catch (cause: unknown) {
    if (cause instanceof DOMException && cause.name === "TimeoutError") {
      throw new ApiError("TIMEOUT", "Request timed out. Please try again.", 0);
    }
    throw cause;
  } finally {
    timeout.clear();
  }
}
