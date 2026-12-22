"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ErrorState, LoadingState } from "@/components/layout/states";
import { Badge } from "@/components/ui/badge";
import { suggestedQuestions } from "@/features/public-portal/content";
import { ChatPanel } from "./chat-panel";
import { useChat } from "./use-chat";
import { usePublicSession } from "./use-public-session";

export function PublicChatView() {
  const session = usePublicSession();
  const chat = useChat({ mode: "public" });
  const showSuggestions = chat.messages.length === 0 && !chat.isLoading && !chat.streaming;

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
          Answers are limited to public knowledge bases. Questions stay in memory for this session.{" "}
          <Link
            className="underline underline-offset-2 hover:text-foreground"
            href="/public/privacy"
          >
            Privacy &amp; model notice
          </Link>
          .
        </p>
      </div>
      {showSuggestions && (
        <section
          aria-labelledby="public-suggestions-title"
          className="rounded-card border bg-card p-4"
        >
          <h2 id="public-suggestions-title" className="text-sm font-semibold">
            Try asking
          </h2>
          <p className="text-xs text-muted-foreground">
            Example questions from the captured LDA corpus. You can edit them after sending.
          </p>
          <ul className="mt-3 flex flex-wrap gap-2">
            {suggestedQuestions.map((question) => (
              <li key={question}>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => void chat.submit(question)}
                >
                  {question}
                </Button>
              </li>
            ))}
          </ul>
        </section>
      )}
      <ChatPanel
        messages={chat.messages}
        streaming={chat.streaming}
        isLoading={chat.isLoading}
        queryError={chat.queryError}
        streamError={chat.error}
        emptyTitle="Ask about LDA services"
        emptyDescription="Ask about One Window forms, building rules, the Master Plan or public notices. Answers cite their public sources."
        onSubmit={(question) => chat.submit(question)}
        onStop={chat.stop}
        feedbackMode="public"
      />
    </div>
  );
}
