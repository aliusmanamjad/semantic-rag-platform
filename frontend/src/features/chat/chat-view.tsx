"use client";

import { useState } from "react";
import { ChatPanel } from "./chat-panel";
import { ConversationSidebar } from "./conversation-sidebar";
import { conversationErrorMessage } from "./errors";
import { useChat } from "./use-chat";
import { useConversations } from "./use-conversations";

export function ChatView() {
  const controller = useConversations(true);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);
  const chat = useChat({
    mode: "authenticated",
    conversationId: selectedId,
    onDone: () => controller.refresh(),
  });

  const submit = async (question: string) => {
    setStartError(null);
    let activeId = selectedId;
    if (activeId === null) {
      setStarting(true);
      try {
        const conversation = await controller.create();
        activeId = conversation.id;
        setSelectedId(conversation.id);
      } catch (cause: unknown) {
        setStartError(conversationErrorMessage(cause, "start"));
        return;
      } finally {
        setStarting(false);
      }
    }
    await chat.submit(question, activeId);
  };

  return (
    <div className="grid min-h-[36rem] gap-4 lg:grid-cols-[18rem_minmax(0,1fr)]">
      <ConversationSidebar
        controller={controller}
        selectedId={selectedId}
        onSelect={(id) => setSelectedId(id === "" ? null : id)}
        onCreated={setSelectedId}
      />
      <div className="min-w-0 space-y-2">
        {startError !== null && (
          <p
            role="alert"
            className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
          >
            {startError}
          </p>
        )}
        <ChatPanel
          messages={chat.messages}
          streaming={chat.streaming}
          isLoading={chat.isLoading || starting}
          queryError={chat.queryError}
          streamError={chat.error}
          emptyTitle="No messages yet"
          emptyDescription="Ask a question to get a grounded, cited answer."
          onSubmit={(question) => void submit(question)}
          onStop={chat.stop}
        />
      </div>
    </div>
  );
}
