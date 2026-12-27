"use client";

import { Composer } from "./composer";
import { MessageList } from "./message-list";
import type { ChatMessageView } from "./types";

interface ChatPanelProps {
  messages: ChatMessageView[];
  streaming: boolean;
  isLoading: boolean;
  queryError: string | null;
  streamError: string | null;
  emptyTitle: string;
  emptyDescription: string;
  onSubmit: (question: string) => Promise<void> | void;
  onStop: () => void;
  feedbackMode: "authenticated" | "public";
}

export function ChatPanel({
  messages,
  streaming,
  isLoading,
  queryError,
  streamError,
  emptyTitle,
  emptyDescription,
  onSubmit,
  onStop,
  feedbackMode,
}: ChatPanelProps) {
  return (
    <section className="flex min-h-[36rem] flex-col gap-4 lg:h-full lg:min-h-0" aria-label="Chat">
      {streamError !== null && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {streamError}
        </p>
      )}
      <MessageList
        messages={messages}
        isLoading={isLoading}
        error={queryError}
        emptyTitle={emptyTitle}
        emptyDescription={emptyDescription}
        feedbackMode={feedbackMode}
      />
      <div className="mt-auto rounded-card border bg-card p-3">
        <Composer streaming={streaming} onSubmit={onSubmit} onStop={onStop} />
      </div>
    </section>
  );
}
