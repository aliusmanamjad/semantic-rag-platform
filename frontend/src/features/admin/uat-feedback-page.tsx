"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { apiQueries } from "@/lib/api/queries";
import type { UatParticipant, UatTurn } from "@/lib/api/types";

function fmt(value: string | null | undefined) {
  if (!value) return "?";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

function verdictVariant(v: UatTurn["verdict"]) {
  if (v === "approved") return "success" as const;
  if (v === "disapproved") return "destructive" as const;
  return "secondary" as const;
}

function Trace({ trace }: { trace: Record<string, unknown> | null }) {
  if (!trace) return <p className="text-xs text-muted-foreground">No execution trace recorded.</p>;
  const api = trace.api as Record<string, unknown> | undefined;
  const result = trace.result as Record<string, unknown> | undefined;
  const tokens = trace.tokens as Record<string, unknown> | undefined;
  const err = trace.error as Record<string, unknown> | undefined;
  return (
    <div className="mt-2 grid gap-1 rounded-md border bg-muted/30 p-2 text-xs text-muted-foreground">
      <div><span className="font-medium text-foreground">API:</span> {String(api?.method ?? "")} {String(api?.route ?? "")} ({String(api?.status ?? "")})</div>
      <div><span className="font-medium text-foreground">Result:</span> {String(result?.evidence_level ?? "")} / {String(result?.confidence ?? "")} / sources {String(result?.sources_count ?? 0)} / complete {String(result?.complete ?? "")}</div>
      <div><span className="font-medium text-foreground">Tokens:</span> {tokens ? `prompt ${String(tokens.prompt_tokens ?? "?")}, completion ${String(tokens.completion_tokens ?? "?")}, total ${String(tokens.total_tokens ?? "?")}` : "not reported by provider"}</div>
      {err ? <div className="text-destructive"><span className="font-medium">Error:</span> {String(err.code ?? "unknown")}</div> : null}
    </div>
  );
}

function TurnCard({ turn, index }: { turn: UatTurn; index: number }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-md border p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-1">
          <p className="text-sm font-medium">Q{index + 1}. {turn.question}</p>
          <p className="text-xs text-muted-foreground">{fmt(turn.created_at)}</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={verdictVariant(turn.verdict)}>{turn.verdict ?? "no feedback"}</Badge>
          <Button type="button" variant="ghost" size="sm" onClick={() => setOpen((v) => !v)}>
            {open ? "Hide trace" : "Show trace"}
          </Button>
        </div>
      </div>
      <div className="mt-2 space-y-2">
        <div>
          <p className="text-xs font-medium text-muted-foreground">Answer</p>
          <p className="whitespace-pre-wrap text-sm">{turn.answer}</p>
        </div>
        {turn.comment ? (
          <div>
            <p className="text-xs font-medium text-muted-foreground">User comment</p>
            <p className="whitespace-pre-wrap text-sm">{turn.comment}</p>
          </div>
        ) : null}
        {open ? <Trace trace={turn.execution_trace} /> : null}
      </div>
    </div>
  );
}

function ParticipantCard({ participant }: { participant: UatParticipant }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>{participant.name}</CardTitle>
            <CardDescription>{participant.contact}</CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            <Badge variant="secondary">{participant.question_count} questions</Badge>
            <Badge variant="success">{participant.approved_count} approved</Badge>
            <Badge variant="destructive">{participant.disapproved_count} disapproved</Badge>
            <Badge variant="secondary">{participant.feedback_count} feedbacks</Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {participant.turns.length === 0 ? (
          <p className="text-sm text-muted-foreground">No questions recorded.</p>
        ) : (
          participant.turns.map((turn, i) => <TurnCard key={turn.id} turn={turn} index={i} />)
        )}
      </CardContent>
    </Card>
  );
}

function asNum(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

function LlmStats({ participants, open, onToggle }: { participants: UatParticipant[]; open: boolean; onToggle: () => void }) {
  const stats = useMemo(() => {
    const turns = participants.flatMap((p) => p.turns);
    let llmCalls = 0;
    let promptTokens = 0;
    let completionTokens = 0;
    let totalTokens = 0;
    let tokenReports = 0;
    let errors = 0;
    const models = new Set<string>();
    for (const turn of turns) {
      const trace = (turn.execution_trace ?? {}) as Record<string, unknown>;
      const llm = (trace.llm ?? {}) as Record<string, unknown>;
      const tokens = (trace.tokens ?? {}) as Record<string, unknown>;
      const err = trace.error as Record<string, unknown> | undefined;
      if (llm.called === true) llmCalls += 1;
      if (typeof llm.model === "string" && llm.model) models.add(llm.model);
      if (trace.tokens && typeof trace.tokens === "object") {
        tokenReports += 1;
        promptTokens += asNum(tokens.prompt_tokens);
        completionTokens += asNum(tokens.completion_tokens);
        totalTokens += asNum(tokens.total_tokens);
      }
      if (err && typeof err.code === "string") errors += 1;
    }
    return { turns: turns.length, llmCalls, promptTokens, completionTokens, totalTokens, tokenReports, errors, models: [...models] };
  }, [participants]);

  return (
    <Card aria-labelledby="llm-stats-title">
      <CardHeader className="py-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle id="llm-stats-title">LLM stats (this page)</CardTitle>
            <CardDescription>Temporary UAT view. Totals are calculated from execution traces on the participants currently loaded.</CardDescription>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={onToggle} aria-expanded={open} aria-controls="llm-stats-body">
            {open ? "Collapse" : "Expand"}
          </Button>
        </div>
      </CardHeader>
      {open ? (
        <CardContent id="llm-stats-body" className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-md border p-3"><p className="text-xs text-muted-foreground">Questions / turns</p><p className="text-lg font-semibold">{stats.turns}</p></div>
          <div className="rounded-md border p-3"><p className="text-xs text-muted-foreground">LLM calls (recorded)</p><p className="text-lg font-semibold">{stats.llmCalls}</p></div>
          <div className="rounded-md border p-3"><p className="text-xs text-muted-foreground">Total tokens</p><p className="text-lg font-semibold">{stats.tokenReports ? stats.totalTokens : "N/A"}</p><p className="text-xs text-muted-foreground">{stats.tokenReports ? `prompt ${stats.promptTokens} ? completion ${stats.completionTokens}` : "provider did not report usage"}</p></div>
          <div className="rounded-md border p-3"><p className="text-xs text-muted-foreground">Errors / models</p><p className="text-lg font-semibold">{stats.errors}</p><p className="text-xs text-muted-foreground">{stats.models.length ? stats.models.join(", ") : "no model recorded"}</p></div>
        </CardContent>
      ) : null}
    </Card>
  );
}

export function UatFeedbackPage() {
  const [offset, setOffset] = useState(0);
  const [statsOpen, setStatsOpen] = useState(true);
  const limit = 20;
  const query = useQuery(apiQueries.uatParticipants({ limit, offset }));

  if (query.isLoading) return <LoadingState label="Loading UAT feedback..." />;
  if (query.error) return <ErrorState title="Could not load UAT feedback" description={query.error instanceof Error ? query.error.message : "Unknown error"} />;

  const data = query.data;
  if (!data || data.items.length === 0) {
    return <EmptyState title="No UAT participants yet" description="When a public UAT user registers and asks questions, their transcript and feedback will appear here." />;
  }

  return (
    <div className="space-y-4">
      <LlmStats participants={data.items} open={statsOpen} onToggle={() => setStatsOpen((v) => !v)} />
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">Showing {data.items.length} of {data.total} participants. Temporary UAT view for presentation.</p>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset((v) => Math.max(0, v - limit))}>Previous</Button>
          <Button variant="outline" size="sm" disabled={offset + limit >= data.total} onClick={() => setOffset((v) => v + limit)}>Next</Button>
        </div>
      </div>
      {data.items.map((p) => (
        <ParticipantCard key={`${p.name}-${p.contact}`} participant={p} />
      ))}
    </div>
  );
}
