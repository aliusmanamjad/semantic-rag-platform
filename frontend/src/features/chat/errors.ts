import { ApiError } from "@/lib/api/client";
import type { StreamErrorEvent } from "@/lib/api/types";

export function chatErrorMessage(error: unknown): string {
  if (error instanceof DOMException && error.name === "AbortError") {
    return "The request was stopped before an answer was completed.";
  }
  if (error instanceof ApiError && error.status === 404) {
    return "Public chat is unavailable.";
  }
  if (error instanceof ApiError && error.status === 429) {
    return "Too many requests. Please wait before trying again.";
  }
  if (error instanceof ApiError && error.status === 503) {
    return "The answer service is unavailable. Please try again.";
  }
  return "Unable to complete the request. Please try again.";
}

export function streamErrorMessage(event: StreamErrorEvent): string {
  if (event.code === "RATE_LIMITED") return chatErrorMessage(new ApiError(event.code, "", 429));
  if (event.code === "SERVICE_UNAVAILABLE" || event.code === "LLM_UNAVAILABLE") {
    return chatErrorMessage(new ApiError(event.code, "", 503));
  }
  return "The answer stream ended with an error. Please try again.";
}

export function conversationErrorMessage(error: unknown, action: string): string {
  if (error instanceof ApiError && error.status === 404) {
    return "That conversation is no longer available.";
  }
  return `Unable to ${action} the conversation. Please try again.`;
}
