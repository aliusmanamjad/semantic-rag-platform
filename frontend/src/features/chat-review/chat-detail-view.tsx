"use client";

import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { adminErrorMessage } from "@/features/admin/errors";
import { ApiError } from "@/lib/api/client";
import type { ChatMessageRead } from "@/lib/api/types";
import { useChat } from "./use-chats";

type Variant = NonNullable<BadgeProps["variant"]>;

const statusVariants: Record<ChatMessageRead["status"], Variant> = {
  COMPLETE: "success",
  INCOMPLETE: "warning",
  FAILED: "destructive",
};

function MessageCard({ message }: { message: ChatMessageRead }) {
  const assistant = message.role === "ASSISTANT";
  return (
    <article className="space-y-2 rounded-md border p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={assistant ? "secondary" : "outline"}>{message.role}</Badge>
        <Badge variant={statusVariants[message.status]}>{message.status}</Badge>
        {assistant && (
          <span className="text-xs text-muted-foreground">{message.source_count} source(s)</span>
        )}
        {assistant && message.latency_ms !== null && message.latency_ms !== undefined && (
          <span className="text-xs text-muted-foreground">
            {message.latency_ms.toLocaleString()} ms
            {message.first_token_ms !== null && message.first_token_ms !== undefined
              ? ` · first token ${message.first_token_ms.toLocaleString()} ms`
              : ""}
          </span>
        )}
        <span className="ml-auto text-xs text-muted-foreground">
          {new Date(message.created_at).toLocaleString()}
        </span>
      </div>
      <p className="whitespace-pre-wrap text-sm">{message.content}</p>
    </article>
  );
}

export function ChatDetailView({ conversationId }: { conversationId: string }) {
  const controller = useChat(conversationId);

  if (controller.isLoading) return <LoadingState label="Loading transcript…" />;
  if (controller.error !== null) {
    return (
      <ErrorState
        title="Transcript unavailable"
        description={adminErrorMessage(controller.error, "load the transcript")}
        requestId={controller.error instanceof ApiError ? controller.error.requestId : undefined}
      >
        <Button type="button" onClick={() => void controller.refresh()}>
          Retry
        </Button>
      </ErrorState>
    );
  }

  const detail = controller.detail;
  if (detail === undefined) return null;
  const { conversation, messages } = detail;

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>{conversation.title}</CardTitle>
          <CardDescription>
            {conversation.owner_email ?? "Public session"} · {conversation.message_count} message(s)
            · started {new Date(conversation.created_at).toLocaleString()}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2 text-xs text-muted-foreground">
          <span className="rounded-md border px-2 py-1 font-mono">{conversation.id}</span>
          {conversation.public_session_id !== null &&
            conversation.public_session_id !== undefined && (
              <span className="rounded-md border px-2 py-1">
                Public session {conversation.public_session_id}
              </span>
            )}
        </CardContent>
      </Card>

      {messages.length === 0 ? (
        <EmptyState
          title="No messages"
          description="This conversation has no stored messages yet."
        />
      ) : (
        <div className="space-y-3">
          {messages.map((message) => (
            <MessageCard key={message.id} message={message} />
          ))}
        </div>
      )}
    </div>
  );
}
