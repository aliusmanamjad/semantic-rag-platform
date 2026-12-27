"use client";

import { useQuery } from "@tanstack/react-query";
import { HardDrive, Settings } from "lucide-react";
import { ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { adminErrorMessage } from "@/features/admin/errors";
import { DocumentChunkExplorer } from "@/features/admin/document-chunk-explorer";
import { apiQueries } from "@/lib/api/queries";

const chunkingStrategyLabels: Record<string, string> = {
  recursive_character: "Recursive character splitting (page-aware)",
};

function chunkingStrategyLabel(strategy: string): string {
  return chunkingStrategyLabels[strategy] ?? strategy;
}

function separatorDescription(separator: string): { label: string; token: string } {
  switch (separator) {
    case "\n\n":
      return { label: "Paragraph break", token: "\\n\\n" };
    case "\n":
      return { label: "Line break", token: "\\n" };
    case ". ":
      return { label: "Sentence end", token: ". " };
    case " ":
      return { label: "Space", token: "space" };
    default:
      return { label: "Custom separator", token: JSON.stringify(separator) };
  }
}

export function EmbeddingChunkConfig() {
  const configQuery = useQuery(apiQueries.pipelineConfig());
  const statsQuery = useQuery(apiQueries.adminStats());

  const config = configQuery.data;
  const stats = statsQuery.data;

  if (configQuery.isPending || statsQuery.isPending) {
    return <LoadingState label="Loading RAG configuration…" />;
  }

  if (!config || !stats || configQuery.error !== null || statsQuery.error !== null) {
    return (
      <ErrorState
        description={adminErrorMessage(
          configQuery.error ?? statsQuery.error,
          "load the embedding and chunk configuration",
        )}
      >
        <Button onClick={() => void configQuery.refetch()}>Retry</Button>
      </ErrorState>
    );
  }

  return (
    <div className="space-y-6">
      <section>
        <h2 className="text-xl font-semibold tracking-tight">Effective RAG configuration</h2>
        <p className="text-sm text-muted-foreground">
          Read-only values that the running pipeline actually uses. They come from deployment
          settings; changing chunking, embedding, or retrieval configuration requires a deployment
          change and reprocessing affected documents.
        </p>
      </section>

      {/* Embedding model (read-only) */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="col-span-full sm:col-span-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex flex-col gap-1">
                <CardTitle>Embedding model</CardTitle>
                <CardDescription className="text-xs">
                  Model used to embed document chunks for retrieval. Read-only.
                </CardDescription>
              </div>
              <Settings className="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
            </CardHeader>
            <CardContent className="pt-4">
              <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Model</dt>
                  <dd className="font-mono text-sm">{config.embedding_model}</dd>
                </div>
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Dimension</dt>
                  <dd className="font-mono text-sm">{config.embedding_dim}</dd>
                </div>
              </dl>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Chunking policy (read-only) */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="col-span-full sm:col-span-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex flex-col gap-1">
                <CardTitle>Chunking policy</CardTitle>
                <CardDescription className="text-xs">
                  Algorithm and parameters applied when documents are split into indexed chunks.
                  Read-only; not editable from this page.
                </CardDescription>
              </div>
              <HardDrive className="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
            </CardHeader>
            <CardContent className="space-y-4 pt-4">
              <dl className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Strategy</dt>
                  <dd className="text-sm font-medium">
                    {chunkingStrategyLabel(config.chunking_strategy)}
                  </dd>
                </div>
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Chunk size</dt>
                  <dd className="text-sm font-mono">
                    {config.chunk_size_chars.toLocaleString("en-US")} characters
                  </dd>
                </div>
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Overlap</dt>
                  <dd className="text-sm font-mono">
                    {config.chunk_overlap_chars.toLocaleString("en-US")} characters
                  </dd>
                </div>
              </dl>
              <div className="space-y-2">
                <p className="text-xs font-medium text-muted-foreground">Split order</p>
                {config.chunk_separators.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No separators configured.</p>
                ) : (
                  <ol className="flex flex-wrap items-center gap-2 text-sm">
                    {config.chunk_separators.map((separator, index) => {
                      const description = separatorDescription(separator);
                      return (
                        <li
                          key={`${index}-${separator}`}
                          className="inline-flex items-center gap-1.5 rounded-md border px-2 py-1"
                        >
                          <span>{description.label}</span>
                          <code className="font-mono text-xs text-muted-foreground">
                            {description.token}
                          </code>
                        </li>
                      );
                    })}
                  </ol>
                )}
                <p className="text-xs text-muted-foreground">
                  The splitter tries each separator in order and falls back to a hard character
                  split when none matches.
                </p>
              </div>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Retrieval settings (read-only) */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="col-span-full sm:col-span-3">
          <Card>
            <CardHeader>
              <div className="flex flex-col gap-1">
                <CardTitle>Retrieval settings</CardTitle>
                <CardDescription className="text-xs">
                  Effective retrieval and ranking options used for each question. Read-only.
                </CardDescription>
              </div>
            </CardHeader>
            <CardContent className="pt-4">
              <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Chunks retrieved</dt>
                  <dd className="text-sm font-mono">{config.retrieval_top_k}</dd>
                </div>
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">
                    Minimum similarity score
                  </dt>
                  <dd className="text-sm font-mono">{config.retrieval_min_score}</dd>
                </div>
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Keyword search</dt>
                  <dd className="text-sm">
                    {config.keyword_search_enabled
                      ? "Enabled (fused with dense results)"
                      : "Disabled (dense retrieval only)"}
                  </dd>
                </div>
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Reranking</dt>
                  <dd className="text-sm">
                    {config.rerank_enabled ? "Enabled (cross-encoder)" : "Disabled"}
                  </dd>
                </div>
              </dl>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Corpus processing totals (read-only) */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="col-span-full sm:col-span-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex flex-col gap-1">
                <CardTitle>Corpus processing totals</CardTitle>
                <CardDescription className="text-xs">
                  Total chunks and embeddings across the whole indexed corpus.
                </CardDescription>
              </div>
              <HardDrive className="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
            </CardHeader>
            <CardContent className="pt-4">
              <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Total chunks</dt>
                  <dd className="font-mono text-sm">{stats.chunks}</dd>
                </div>
                <div className="flex flex-col gap-1">
                  <dt className="text-xs font-medium text-muted-foreground">Total embeddings</dt>
                  <dd className="font-mono text-sm">{stats.embeddings}</dd>
                </div>
              </dl>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Documents and their stored chunks */}
      <section>
        <DocumentChunkExplorer />
      </section>
    </div>
  );
}
