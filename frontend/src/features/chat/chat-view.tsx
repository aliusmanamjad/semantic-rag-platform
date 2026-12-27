"use client";

import { PanelLeft } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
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
  const [listOpen, setListOpen] = useState(false);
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
    <div className="grid gap-4 lg:h-[calc(100vh-12rem)] lg:min-h-[32rem] lg:grid-cols-[18rem_minmax(0,1fr)]">
      <div className="flex min-h-0 flex-col gap-2">
        <Button
          type="button"
          variant="outline"
          className="w-full justify-start lg:hidden"
          aria-expanded={listOpen}
          aria-controls="conversation-panel"
          onClick={() => setListOpen((open) => !open)}
        >
          <PanelLeft className="size-4" aria-hidden="true" />
          {listOpen ? "Hide conversations" : "Conversations"}
        </Button>
        <div
          id="conversation-panel"
          className={cn("min-h-0 lg:block", listOpen ? "block" : "hidden")}
        >
          <ConversationSidebar
            controller={controller}
            selectedId={selectedId}
            onSelect={(id) => {
              setSelectedId(id === "" ? null : id);
              setListOpen(false);
            }}
            onCreated={setSelectedId}
          />
        </div>
      </div>
      <div className="flex min-h-0 min-w-0 flex-col gap-2">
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
          feedbackMode="authenticated"
        />
      </div>
    </div>
  );
}
