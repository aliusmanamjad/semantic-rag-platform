"use client";

import { useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { adminErrorMessage } from "@/features/admin/errors";
import { ApiError } from "@/lib/api/client";
import { apiQueries } from "@/lib/api/queries";
import { ChatDetailView } from "./chat-detail-view";
import { ChatTable } from "./chat-table";
import { useChats } from "./use-chats";

const PAGE_SIZE = 20;

function Metric({
  label,
  value,
  hint,
  unit,
}: {
  label: string;
  value: number | null;
  hint: string;
  unit?: string;
}) {
  return (
    <Card>
      <CardHeader className="gap-1">
        <CardDescription>{label}</CardDescription>
        <CardTitle className="text-3xl tabular-nums">
          {value === null
            ? "—"
            : `${value.toLocaleString()}${unit === undefined ? "" : ` ${unit}`}`}
        </CardTitle>
      </CardHeader>
      <CardContent className="text-xs text-muted-foreground">{hint}</CardContent>
    </Card>
  );
}

export function ChatDashboard() {
  const [offset, setOffset] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const controller = useChats({ limit: PAGE_SIZE, offset });
  const stats = useQuery(apiQueries.adminStats());

  if (controller.isLoading) return <LoadingState label="Loading chat history…" />;
  if (controller.error !== null) {
    return (
      <ErrorState
        title="Chat history unavailable"
        description={adminErrorMessage(controller.error, "load chat history")}
        requestId={controller.error instanceof ApiError ? controller.error.requestId : undefined}
      >
        <Button type="button" onClick={() => void controller.refresh()}>
          Retry
        </Button>
      </ErrorState>
    );
  }

  const data = stats.data;
  const hasPrevious = offset > 0;
  const hasNext = offset + controller.items.length < controller.total;

  return (
    <div className="space-y-6">
      <section aria-labelledby="chat-metrics-heading" className="space-y-4">
        <div>
          <h2 id="chat-metrics-heading" className="text-lg font-semibold">
            Chat metrics
          </h2>
          <p className="text-sm text-muted-foreground">
            Counts reported by the API. Accuracy, latency, token usage and feedback require new
            instrumentation and are not shown until they are recorded.
          </p>
        </div>
        {data === undefined ? (
          <LoadingState label="Loading chat metrics…" />
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <Metric
                label="Active chats"
                value={data.conversations_active}
                hint="Conversations with messages in the recent window"
              />
              <Metric
                label="Total chats"
                value={data.conversations_total}
                hint="All conversations, user and public"
              />
              <Metric
                label="Chat users"
                value={data.chat_users}
                hint="Distinct signed-in and public chat identities"
              />
              <Metric label="Messages" value={data.messages_total} hint="All stored messages" />
              <Metric
                label="Assistant answers"
                value={data.assistant_messages}
                hint="Model responses recorded"
              />
              <Metric
                label="Answers with sources"
                value={data.answers_with_sources}
                hint="Responses carrying citations"
              />
              <Metric
                label="Incomplete answers"
                value={data.incomplete_messages}
                hint="Streams that ended before completion"
              />
              <Metric
                label="Avg answer latency"
                value={data.average_latency_ms ?? null}
                hint="Across recorded assistant answers"
                unit="ms"
              />
              <Metric
                label="Avg first token"
                value={data.average_first_token_ms ?? null}
                hint="Time until the first streamed token"
                unit="ms"
              />
            </div>
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Frequently queried documents</CardTitle>
                <CardDescription>Documents most often cited in stored answers.</CardDescription>
              </CardHeader>
              <CardContent>
                {data.top_documents.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No cited documents yet.</p>
                ) : (
                  <ul className="space-y-2 text-sm">
                    {data.top_documents.map((item) => (
                      <li
                        key={item.document_name}
                        className="flex items-center justify-between gap-3"
                      >
                        <span className="truncate">{item.document_name}</span>
                        <span className="tabular-nums text-muted-foreground">{item.citations}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </section>

      <section aria-labelledby="chat-history-heading" className="space-y-4">
        <div>
          <h2 id="chat-history-heading" className="text-lg font-semibold">
            Chat history
          </h2>
          <p className="text-sm text-muted-foreground">
            Every conversation across users and public sessions. Opening a transcript is audited.
          </p>
        </div>
        {controller.items.length === 0 ? (
          <EmptyState
            title="No conversations yet"
            description="Chats appear here once users start talking to the assistant."
          />
        ) : (
          <Card>
            <ChatTable
              items={controller.items}
              onReview={(conversationId) =>
                setSelectedId((current) => (current === conversationId ? null : conversationId))
              }
              selectedId={selectedId}
            />
          </Card>
        )}
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>{controller.total} conversation(s)</span>
          <div className="flex gap-2">
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={!hasPrevious}
              onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
            >
              Previous
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={!hasNext}
              onClick={() => setOffset(offset + PAGE_SIZE)}
            >
              Next
            </Button>
          </div>
        </div>
      </section>

      {selectedId !== null && (
        <section aria-labelledby="chat-transcript-heading" className="space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 id="chat-transcript-heading" className="text-lg font-semibold">
              Transcript
            </h2>
            <Button type="button" size="sm" variant="ghost" onClick={() => setSelectedId(null)}>
              <X className="size-4" aria-hidden="true" />
              Close
            </Button>
          </div>
          <ChatDetailView conversationId={selectedId} />
        </section>
      )}
    </div>
  );
}
