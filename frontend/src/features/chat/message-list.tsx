import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { MessageBubble } from "./message-bubble";
import type { ChatMessageView } from "./types";

interface MessageListProps {
  messages: ChatMessageView[];
  isLoading: boolean;
  error: string | null;
  emptyTitle: string;
  emptyDescription: string;
}

export function MessageList({
  messages,
  isLoading,
  error,
  emptyTitle,
  emptyDescription,
}: MessageListProps) {
  if (isLoading) return <LoadingState label="Loading conversation…" />;
  if (error !== null) return <ErrorState description={error} />;
  if (messages.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }

  return (
    <div
      role="log"
      aria-label="Conversation"
      aria-live="polite"
      aria-relevant="additions text"
      className="flex max-h-[55vh] min-h-48 flex-col gap-3 overflow-y-auto rounded-card border bg-muted/20 p-3 lg:max-h-none lg:flex-1"
    >
      {messages.map((message) => (
        <MessageBubble key={message.id} message={message} />
      ))}
    </div>
  );
}
