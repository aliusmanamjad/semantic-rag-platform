import { ApiError } from "@/lib/api/client";
import { chatErrorMessage } from "@/features/chat/errors";

export function adminErrorMessage(cause: unknown, action: string): string {
  if (cause instanceof ApiError) {
    if (cause.status === 403 || cause.code === "FORBIDDEN") {
      return `You do not have permission to ${action}.`;
    }
    if (cause.status === 404) {
      return "That item is no longer available. Refresh the list and try again.";
    }
    if (cause.status === 429) {
      return "Too many requests. Wait a moment and try again.";
    }
    return chatErrorMessage(cause);
  }
  return `Could not ${action}. Please try again.`;
}
