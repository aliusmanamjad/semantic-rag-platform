import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { EmbeddingChunkConfig } from "@/features/admin/embedding-chunk-config";

export const metadata: Metadata = {
  title: "Embedding & chunk configuration — Semantic RAG Platform",
};

export default function EmbeddingChunkConfigPage() {
  return (
    <>
      <PageHeader
        title="Embedding & chunk configuration"
        description="Effective RAG pipeline configuration: embedding model, chunking policy, retrieval settings, and corpus processing totals."
      />
      <EmbeddingChunkConfig />
    </>
  );
}
