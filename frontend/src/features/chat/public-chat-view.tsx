"use client";

import { Button } from "@/components/ui/button";
import { ErrorState, LoadingState } from "@/components/layout/states";
import { Badge } from "@/components/ui/badge";
import { ChatPanel } from "./chat-panel";
import { useChat } from "./use-chat";
import { usePublicSession } from "./use-public-session";

export function PublicChatView() {
  const session = usePublicSession();
  const chat = useChat({ mode: "public" });

  if (session.isPending) return <LoadingState label="Preparing public session…" />;
  if (!session.ready) {
    return (
      <ErrorState
        description={session.error ?? "Public chat is unavailable."}
        title="Public chat unavailable"
      >
        <Button type="button" onClick={session.retry}>
          Try again
        </Button>
      </ErrorState>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="warning">Public session</Badge>
        <p className="text-sm text-muted-foreground">
          Answers are limited to public knowledge bases. Do not share sensitive information.
        </p>
      </div>
      <ChatPanel
        messages={chat.messages}
        streaming={chat.streaming}
        isLoading={chat.isLoading}
        queryError={chat.queryError}
        streamError={chat.error}
        emptyTitle="Public chat"
        emptyDescription="Ask a question to search public knowledge bases."
        onSubmit={(question) => chat.submit(question)}
        onStop={chat.stop}
      />
    </div>
  );
}
