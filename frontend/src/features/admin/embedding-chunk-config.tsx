"use client";

import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery } from "@tanstack/react-query";
import { HardDrive, Settings } from "lucide-react";
import { ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { adminErrorMessage } from "@/features/admin/errors";
import { configPatchSchema, type ConfigPatchValues } from "@/features/admin/schemas";
import { DocumentChunkExplorer } from "@/features/admin/document-chunk-explorer";
import { updateConfig } from "@/lib/api/mutations";
import { apiQueries } from "@/lib/api/queries";

export function EmbeddingChunkConfig() {
  const configQuery = useQuery(apiQueries.pipelineConfig());
  const statsQuery = useQuery(apiQueries.adminStats());

  const config = configQuery.data;
  const stats = statsQuery.data;
  const [saveError, setSaveError] = useState<string | null>(null);

  const form = useForm<ConfigPatchValues>({
    resolver: zodResolver(configPatchSchema),
    defaultValues: {
      chunk_size_chars: config?.chunk_size_chars ?? 1000,
      chunk_overlap_chars: config?.chunk_overlap_chars ?? 150,
      retrieval_top_k: config?.retrieval_top_k ?? 5,
    },
  });

  useEffect(() => {
    if (!config) return;
    form.reset({
      chunk_size_chars: config.chunk_size_chars,
      chunk_overlap_chars: config.chunk_overlap_chars,
      retrieval_top_k: config.retrieval_top_k,
    });
  }, [config, form]);

  const update = useMutation({
    mutationFn: updateConfig,
    onSuccess: () => {
      setSaveError(null);
      void configQuery.refetch();
      void statsQuery.refetch();
    },
    onError: (cause: unknown) => {
      setSaveError(adminErrorMessage(cause, "save the configuration"));
    },
  });

  const onSubmit = (values: ConfigPatchValues) => {
    setSaveError(null);
    void update.mutateAsync(values);
  };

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
        <h2 className="text-xl font-semibold tracking-tight">Active RAG configuration</h2>
        <p className="text-sm text-muted-foreground">
          Values reported by the API. Chunk size, overlap, and retrieval top-k can be changed by an
          administrator and are persisted to the database. Changing the embedding model or dimension
          requires a migration and a full reprocessing run.
        </p>
      </section>

      {/* Portion 1: Embedding model (read-only) */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="col-span-full sm:col-span-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex flex-col gap-1">
                <CardTitle>Embedding model</CardTitle>
                <CardDescription className="text-xs">
                  Model used to embed document chunks for retrieval. Read-only.
                </CardDescription>
              </div>
              <Settings className="size-5 text-muted-foreground shrink-0" aria-hidden="true" />
            </CardHeader>
            <CardContent className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-4">
              <div className="flex flex-col gap-1">
                <Label className="text-xs font-medium text-muted-foreground">Model</Label>
                <p className="text-sm font-mono">{config.embedding_model}</p>
              </div>
              <div className="flex flex-col gap-1">
                <Label className="text-xs font-medium text-muted-foreground">Dimension</Label>
                <p className="text-sm font-mono">{config.embedding_dim}</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Portion 2: Chunking filters (editable) */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="col-span-full sm:col-span-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex flex-col gap-1">
                <CardTitle>Chunking filters</CardTitle>
                <CardDescription className="text-xs">
                  Retrieval and chunking parameters applied at index time.
                </CardDescription>
              </div>
              <HardDrive className="size-5 text-muted-foreground shrink-0" aria-hidden="true" />
            </CardHeader>
            <CardContent className="pt-4">
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="retrieval_top_k">Chunks retrieved</Label>
                    <Input
                      id="retrieval_top_k"
                      {...form.register("retrieval_top_k")}
                      type="number"
                      min="1"
                      disabled={update.isPending}
                    />
                    {form.formState.errors.retrieval_top_k?.message && (
                      <p className="text-xs text-destructive">
                        {form.formState.errors.retrieval_top_k.message}
                      </p>
                    )}
                    <span className="text-xs text-muted-foreground">
                      Top-K chunks returned per query
                    </span>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="chunk_size_chars">Chunk size</Label>
                    <Input
                      id="chunk_size_chars"
                      {...form.register("chunk_size_chars")}
                      type="number"
                      min="1"
                      disabled={update.isPending}
                    />
                    {form.formState.errors.chunk_size_chars?.message && (
                      <p className="text-xs text-destructive">
                        {form.formState.errors.chunk_size_chars.message}
                      </p>
                    )}
                    <span className="text-xs text-muted-foreground">Characters per chunk</span>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="chunk_overlap_chars">Overlap size</Label>
                    <Input
                      id="chunk_overlap_chars"
                      {...form.register("chunk_overlap_chars")}
                      type="number"
                      min="0"
                      disabled={update.isPending}
                    />
                    {form.formState.errors.chunk_overlap_chars?.message && (
                      <p className="text-xs text-destructive">
                        {form.formState.errors.chunk_overlap_chars.message}
                      </p>
                    )}
                    <span className="text-xs text-muted-foreground">
                      Overlapping characters between chunks
                    </span>
                  </div>
                </div>
                {saveError !== null && (
                  <p
                    role="alert"
                    className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
                  >
                    {saveError}
                  </p>
                )}
                {update.isSuccess && (
                  <p className="text-xs text-success-foreground">Configuration saved.</p>
                )}
                <Button type="submit" disabled={update.isPending}>
                  {update.isPending ? "Saving…" : "Save configuration"}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Portion 3: Corpus processing totals (read-only) */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="col-span-full sm:col-span-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex flex-col gap-1">
                <CardTitle>Corpus processing totals</CardTitle>
                <CardDescription className="text-xs">
                  Total chunks and embeddings across the whole indexed corpus.
                </CardDescription>
              </div>
              <HardDrive className="size-5 text-muted-foreground shrink-0" aria-hidden="true" />
            </CardHeader>
            <CardContent className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-4">
              <div className="flex flex-col gap-1">
                <Label className="text-xs font-medium text-muted-foreground">Total chunks</Label>
                <p className="text-sm font-mono">{stats.chunks}</p>
              </div>
              <div className="flex flex-col gap-1">
                <Label className="text-xs font-medium text-muted-foreground">
                  Total embeddings
                </Label>
                <p className="text-sm font-mono">{stats.embeddings}</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </section>
      {/* Portion 4: Documents and their stored chunks */}
      <section>
        <DocumentChunkExplorer />
      </section>
    </div>
  );
}
