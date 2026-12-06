import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { ApiKeyManager } from "@/features/api-keys/api-key-manager";

export const metadata: Metadata = { title: "API keys — Semantic RAG Platform" };

export default function ApiKeysPage() {
  return (
    <>
      <PageHeader
        title="API keys"
        description="Create and revoke keys for programmatic access. Keys are displayed once and stored hashed."
      />
      <ApiKeyManager />
    </>
  );
}
