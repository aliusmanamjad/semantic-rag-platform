"use client";

import { Minus, Plus } from "lucide-react";
import { useEffect, useState, type CSSProperties } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { MessageBubble } from "./message-bubble";
import type { ChatMessageView } from "./types";

interface MessageListProps {
  messages: ChatMessageView[];
  isLoading: boolean;
  error: string | null;
  emptyTitle: string;
  emptyDescription: string;
  feedbackMode: "authenticated" | "public";
}

// Answer text sizes cycled by the A-/A+ control; persisted per browser.
const SIZES = ["0.85rem", "0.95rem", "1.05rem", "1.15rem"] as const;
const SIZE_KEY = "chat-answer-size-step";

export function MessageList({
  messages,
  isLoading,
  error,
  emptyTitle,
  emptyDescription,
  feedbackMode,
}: MessageListProps) {
  const [step, setStep] = useState(1);

  useEffect(() => {
    const stored = Number(window.localStorage.getItem(SIZE_KEY));
    // eslint-disable-next-line react-hooks/set-state-in-effect -- restore the persisted preference after hydration
    if (Number.isInteger(stored) && stored >= 0 && stored < SIZES.length) setStep(stored);
  }, []);

  const changeSize = (next: number) => {
    const clamped = Math.min(SIZES.length - 1, Math.max(0, next));
    setStep(clamped);
    window.localStorage.setItem(SIZE_KEY, String(clamped));
  };

  if (isLoading) return <LoadingState label="Loading conversation…" />;
  if (error !== null) return <ErrorState description={error} />;
  if (messages.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }

  const questionFor = (index: number): string => {
    for (let i = index - 1; i >= 0; i -= 1) {
      const candidate = messages[i];
      if (candidate !== undefined && candidate.role === "user") return candidate.content;
    }
    return "";
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs text-muted-foreground">
          Answers are formatted as an ACM-style paper with numbered references.
        </span>
        <div className="flex items-center gap-1">
          <Button
            type="button"
            size="sm"
            variant="ghost"
            aria-label="Decrease answer text size"
            disabled={step === 0}
            onClick={() => changeSize(step - 1)}
          >
            <Minus className="size-4" aria-hidden="true" />
          </Button>
          <span className="text-xs text-muted-foreground" aria-hidden="true">
            A
          </span>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            aria-label="Increase answer text size"
            disabled={step === SIZES.length - 1}
            onClick={() => changeSize(step + 1)}
          >
            <Plus className="size-4" aria-hidden="true" />
          </Button>
        </div>
      </div>
      <div
        role="log"
        aria-label="Conversation"
        aria-live="polite"
        aria-relevant="additions text"
        style={{ "--chat-answer-size": SIZES[step] } as CSSProperties}
        className="flex max-h-[55vh] min-h-48 flex-col gap-3 overflow-y-auto rounded-card border bg-muted/20 p-3 lg:max-h-none lg:flex-1"
      >
        {messages.map((message, index) => (
          <MessageBubble
            key={message.id}
            message={message}
            question={message.role === "assistant" ? questionFor(index) : undefined}
            feedbackMode={feedbackMode}
          />
        ))}
      </div>
    </div>
  );
}
