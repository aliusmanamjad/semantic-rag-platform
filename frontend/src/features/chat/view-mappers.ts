import type { Message } from "@/lib/api/types";
import type { ChatMessageView } from "./types";

export function messageToView(message: Message): ChatMessageView {
  return {
    id: message.id,
    role: message.role,
    content: message.content,
    sources: message.sources,
    status: message.status,
    createdAt: message.created_at,
  };
}
