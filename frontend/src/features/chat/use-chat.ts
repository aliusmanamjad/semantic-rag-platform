"use client";

import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { publicChat, ragChat } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";
import type { RagAnswer, RagStreamEvent } from "@/lib/api/types";
import { chatErrorMessage, streamErrorMessage } from "./errors";
import type { ChatMessageView, ChatMode } from "./types";
import { messageToView } from "./view-mappers";

interface UseChatOptions {
  mode: ChatMode;
  conversationId?: string | null;
  onDone?: () => Promise<void> | void;
}

function replaceLastAssistant(
  messages: ChatMessageView[] | null,
  update: (message: ChatMessageView) => ChatMessageView,
): ChatMessageView[] | null {
  if (messages === null) return null;
  const last = messages.at(-1);
  if (last?.role !== "assistant") return messages;
  const next = [...messages];
  next[next.length - 1] = update(last);
  return next;
}

function markIncomplete(messages: ChatMessageView[] | null): ChatMessageView[] | null {
  return replaceLastAssistant(messages, (message) =>
    message.status === "streaming" ? { ...message, status: "incomplete" } : message,
  );
}

export function useChat({ mode, conversationId, onDone }: UseChatOptions) {
  const enabled =
    mode === "authenticated" && conversationId !== null && conversationId !== undefined;
  const query = useQuery({
    ...apiQueries.messages(conversationId ?? ""),
    enabled,
  });
  const [liveMessages, setLiveMessages] = useState<ChatMessageView[] | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const mountedRef = useRef(false);
  const streamingRef = useRef(false);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    if (streamingRef.current) return;
    setLiveMessages(null);
    setError(null);
  }, [conversationId]);

  const baseMessages = query.data?.items.map(messageToView) ?? [];
  const messages = liveMessages ?? baseMessages;

  const handleEvent = (
    event: RagStreamEvent,
    state: { answer: RagAnswer | null; error: string | null },
  ) => {
    switch (event.type) {
      case "token":
        setLiveMessages((current) =>
          replaceLastAssistant(current, (message) => ({
            ...message,
            content: message.content + event.delta,
          })),
        );
        break;
      case "sources":
        setLiveMessages((current) =>
          replaceLastAssistant(current, (message) => ({ ...message, sources: event.sources })),
        );
        break;
      case "done":
        state.answer = event.answer;
        setLiveMessages((current) =>
          replaceLastAssistant(current, (message) => ({
            ...message,
            content: event.answer.answer,
            sources: event.answer.sources,
            evidenceLevel: event.answer.evidence_level,
            confidence: event.answer.confidence,
            status: "complete",
          })),
        );
        break;
      case "error":
        state.error = streamErrorMessage(event);
        break;
    }
  };

  const submit = async (question: string, overrideId?: string | null) => {
    if (streamingRef.current) return;
    const activeId = overrideId === undefined ? conversationId : overrideId;
    const transcript = liveMessages ?? baseMessages;
    const now = new Date().toISOString();
    const next: ChatMessageView[] = [
      ...transcript,
      {
        id: `local-user-${now}`,
        role: "user",
        content: question,
        sources: [],
        status: "complete",
        createdAt: now,
      },
      {
        id: `local-assistant-${now}`,
        role: "assistant",
        content: "",
        sources: [],
        status: "streaming",
        createdAt: now,
      },
    ];
    const state: { answer: RagAnswer | null; error: string | null } = {
      answer: null,
      error: null,
    };
    const controller = new AbortController();
    abortRef.current = controller;
    setError(null);
    setLiveMessages(next);
    setStreaming(true);
    streamingRef.current = true;

    const stream = mode === "public" ? publicChat : ragChat;
    const messageRef = next[next.length - 1]?.id;
    try {
      await stream(
        {
          question,
          conversation_id: mode === "authenticated" ? (activeId ?? null) : undefined,
          ...(mode === "public" && messageRef ? { message_ref: messageRef } : {}),
        } as Parameters<typeof stream>[0],
        (event) => handleEvent(event, state),
        controller.signal,
      );
    } catch (cause: unknown) {
      if (
        controller.signal.aborted ||
        (cause instanceof DOMException && cause.name === "AbortError")
      ) {
        state.error = "The request was stopped before an answer was completed.";
      } else {
        state.error = chatErrorMessage(cause);
      }
    } finally {
      streamingRef.current = false;
      if (!mountedRef.current) return;
      setStreaming(false);
      abortRef.current = null;
      if (state.error !== null) {
        setError(state.error);
        setLiveMessages((current) => markIncomplete(current));
      }
      if (state.answer !== null) {
        try {
          await onDone?.();
        } catch {
          setError("Answer received, but the conversation list could not be refreshed.");
        }
      }
    }
  };

  return {
    messages,
    streaming,
    error,
    queryError: enabled && query.error !== null ? chatErrorMessage(query.error) : null,
    isLoading: enabled && query.isPending,
    submit,
    stop: () => abortRef.current?.abort(),
  };
}
