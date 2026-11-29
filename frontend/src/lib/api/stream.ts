import type { z } from "zod";
import { ApiError, canRefreshPath, refreshAccessToken, type ApiRequestPath } from "./client";
import { errorResponseSchema } from "./schemas";

export function splitSseFrames(buffer: string): { frames: string[]; remainder: string } {
  const parts = buffer.replaceAll("\r\n", "\n").split("\n\n");
  const remainder = parts.pop() ?? "";
  return { frames: parts, remainder };
}

export function frameData(frame: string): string | null {
  const dataLines = frame
    .split("\n")
    .filter((line) => line.startsWith("data:"))
    .map((line) => line.slice(5).trim());
  return dataLines.length === 0 ? null : dataLines.join("\n");
}

function decodeEvent<T>(data: string, status: number, schema?: z.ZodType<T>): T {
  let value: unknown;
  try {
    value = JSON.parse(data);
  } catch (error: unknown) {
    if (error instanceof SyntaxError) {
      throw new ApiError("INVALID_STREAM_EVENT", "Malformed stream event", status);
    }
    throw error;
  }
  if (schema === undefined) return value as T;
  const parsed = schema.safeParse(value);
  if (!parsed.success) {
    throw new ApiError("INVALID_STREAM_EVENT", "Malformed stream event", status);
  }
  return parsed.data;
}

async function streamError(response: Response): Promise<ApiError> {
  const payload: unknown = await response.json().catch(() => null);
  const parsed = errorResponseSchema.safeParse(payload);
  return parsed.success
    ? new ApiError(parsed.data.error.code, parsed.data.error.message, response.status)
    : new ApiError("STREAM_FAILED", "Stream failed. Please try again.", response.status);
}

export interface StreamOptions<T> {
  body: unknown;
  onEvent: (event: T) => void;
  signal?: AbortSignal;
  schema?: z.ZodType<T>;
  isTerminal?: (event: T) => boolean;
}

function emitFrames<T>(frames: string[], status: number, options: StreamOptions<T>): boolean {
  for (const frame of frames) {
    const data = frameData(frame);
    if (data === null) continue;
    const event = decodeEvent<T>(data, status, options.schema);
    options.onEvent(event);
    if (options.isTerminal?.(event) === true) return true;
  }
  return false;
}

function streamInit(body: unknown, signal: AbortSignal | undefined): RequestInit {
  return {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify(body),
    signal,
  };
}

export async function streamSse<T>(path: ApiRequestPath, options: StreamOptions<T>): Promise<void> {
  let response = await fetch(path, streamInit(options.body, options.signal));
  if (response.status === 401 && canRefreshPath(path)) {
    try {
      await refreshAccessToken();
      response = await fetch(path, streamInit(options.body, options.signal));
    } catch {
      // Keep the original unauthorized stream response and its contract error.
    }
  }
  if (!response.ok) throw await streamError(response);
  if (!response.body) throw new ApiError("NO_STREAM", "Stream unavailable", response.status);

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let terminal = false;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const { frames, remainder } = splitSseFrames(buffer);
      buffer = remainder;
      if (emitFrames(frames, response.status, options)) {
        terminal = true;
        break;
      }
    }
    if (!terminal && buffer.trim().length > 0) {
      buffer += `${decoder.decode()}\n\n`;
      emitFrames(splitSseFrames(buffer).frames, response.status, options);
    }
  } finally {
    reader.releaseLock();
  }
}
