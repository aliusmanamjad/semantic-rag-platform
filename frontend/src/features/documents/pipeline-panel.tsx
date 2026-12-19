"use client";

import { useQuery } from "@tanstack/react-query";
import { Check, CircleDashed, LoaderCircle, X } from "lucide-react";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { Document, ProcessingJob } from "@/lib/api/types";
import { apiQueries } from "@/lib/api/queries";

const steps = [
  { step: "VALIDATE", label: "Validate file" },
  { step: "EXTRACT", label: "Extract text" },
  { step: "OCR", label: "OCR pages" },
  { step: "NORMALIZE", label: "Normalize text" },
  { step: "DEDUPE", label: "Duplicate check" },
  { step: "CHUNK", label: "Chunk text" },
  { step: "EMBED", label: "Embed chunks" },
  { step: "INDEX", label: "Index version" },
] as const;

type StepStatus = ProcessingJob["status"] | "PENDING";
type Variant = NonNullable<BadgeProps["variant"]>;

const statusVariants: Record<StepStatus, Variant> = {
  PENDING: "outline",
  RUNNING: "secondary",
  SUCCEEDED: "success",
  FAILED: "destructive",
};

function latestByStep(jobs: ProcessingJob[]): Map<string, ProcessingJob> {
  const latest = new Map<string, ProcessingJob>();
  for (const job of jobs) {
    const current = latest.get(job.step);
    if (current === undefined || job.attempt > current.attempt) latest.set(job.step, job);
  }
  return latest;
}

function formatDuration(job: ProcessingJob | undefined): string | null {
  if (job?.started_at === undefined || job.started_at === null) return null;
  if (job.finished_at === undefined || job.finished_at === null) return null;
  const ms = new Date(job.finished_at).getTime() - new Date(job.started_at).getTime();
  if (!Number.isFinite(ms) || ms < 0) return null;
  if (ms < 1000) return `${ms} ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)} s`;
  return `${Math.floor(ms / 60_000)} m ${Math.round((ms % 60_000) / 1000)} s`;
}

function StepIcon({ status }: { status: StepStatus }) {
  if (status === "SUCCEEDED") return <Check className="size-4 text-success" aria-hidden="true" />;
  if (status === "FAILED") return <X className="size-4 text-destructive" aria-hidden="true" />;
  if (status === "RUNNING")
    return <LoaderCircle className="size-4 animate-spin text-primary" aria-hidden="true" />;
  return <CircleDashed className="size-4 text-muted-foreground" aria-hidden="true" />;
}

export function PipelineStepper({
  jobs,
  status,
}: {
  jobs: ProcessingJob[];
  status: Document["status"];
}) {
  const latest = latestByStep(jobs);
  const succeeded = steps.filter(({ step }) => latest.get(step)?.status === "SUCCEEDED").length;
  const running = steps.some(({ step }) => latest.get(step)?.status === "RUNNING");
  const failed = steps.some(({ step }) => latest.get(step)?.status === "FAILED");
  const completed = status === "INDEXED" ? steps.length : succeeded;
  const percent =
    status === "INDEXED" ? 100 : Math.min(99, Math.round((succeeded / steps.length) * 100));

  return (
    <div className="space-y-5">
      <div className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span className="font-medium">Pipeline progress</span>
          <span className="tabular-nums text-muted-foreground">
            {completed}/{steps.length} steps · {percent}%
          </span>
        </div>
        <div
          role="progressbar"
          aria-label="Pipeline progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={percent}
          className="h-2.5 overflow-hidden rounded-full bg-muted shadow-inner"
        >
          <div
            className={cn(
              "h-full rounded-full bg-linear-to-r from-brand to-brand-accent transition-[width] duration-700 ease-out",
              running && "animate-pulse",
              failed && "from-destructive to-warning",
            )}
            style={{ width: `${percent}%` }}
          />
        </div>
      </div>

      <ol className="space-y-1">
        {steps.map(({ step, label }, index) => {
          const job = latest.get(step);
          // A published document has completed every stage; a leftover
          // PENDING OCR row (OCR not needed) must not look unfinished.
          const stepStatus: StepStatus =
            status === "INDEXED" ? "SUCCEEDED" : (job?.status ?? "PENDING");
          const duration = formatDuration(job);
          const last = index === steps.length - 1;
          return (
            <li key={step} className="relative flex gap-3">
              {!last && (
                <span
                  aria-hidden="true"
                  className={cn(
                    "absolute left-4 top-9 h-[calc(100%-1.75rem)] w-px -translate-x-1/2 bg-border",
                    stepStatus === "SUCCEEDED" && "bg-success/50",
                  )}
                />
              )}
              <span
                className={cn(
                  "relative z-10 flex size-8 shrink-0 items-center justify-center rounded-full border bg-card shadow-sm",
                  stepStatus === "SUCCEEDED" && "border-success/40 bg-success/10",
                  stepStatus === "FAILED" && "border-destructive/40 bg-destructive/10",
                  stepStatus === "RUNNING" && "border-primary/50 bg-primary/10",
                )}
              >
                <StepIcon status={stepStatus} />
              </span>
              <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2 pb-4">
                <span className="text-sm font-medium">{label}</span>
                <Badge variant={statusVariants[stepStatus]}>{stepStatus}</Badge>
                {job !== undefined && job.attempt > 1 && (
                  <span className="text-xs text-muted-foreground">attempt {job.attempt}</span>
                )}
                {duration !== null && (
                  <span className="ml-auto text-xs tabular-nums text-muted-foreground">
                    {duration}
                  </span>
                )}
                {job?.error_code !== undefined && job?.error_code !== null && (
                  <p className="w-full text-xs text-destructive">{job.error_code}</p>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function ConfigRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-wrap justify-between gap-2 border-b py-1.5 text-sm last:border-0">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="font-medium">{value}</dd>
    </div>
  );
}

function PipelineConfig() {
  const query = useQuery(apiQueries.pipelineConfig());
  if (query.isPending) {
    return <p className="text-sm text-muted-foreground">Loading configuration…</p>;
  }
  if (query.error !== null) {
    return (
      <p role="alert" className="text-sm text-destructive">
        The active configuration could not be loaded.
      </p>
    );
  }
  const config = query.data;
  return (
    <dl>
      <ConfigRow
        label="Embedding model"
        value={`${config.embedding_model} (${config.embedding_dim}-d)`}
      />
      <ConfigRow label="Chunk size" value={`${config.chunk_size_chars} chars`} />
      <ConfigRow label="Chunk overlap" value={`${config.chunk_overlap_chars} chars`} />
      <ConfigRow
        label="Chunks retrieved"
        value={`${config.retrieval_top_k} (min score ${config.retrieval_min_score})`}
      />
      <ConfigRow label="LLM" value={`${config.llm_model} via ${config.llm_provider}`} />
    </dl>
  );
}

export function PipelinePanel({
  jobs,
  status,
}: {
  jobs: ProcessingJob[];
  status: Document["status"];
}) {
  return (
    <div className="space-y-6">
      <PipelineStepper jobs={jobs} status={status} />
      <div>
        <h3 className="mb-2 text-sm font-semibold">Active configuration</h3>
        <PipelineConfig />
      </div>
    </div>
  );
}
