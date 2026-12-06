"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { apiQueries } from "@/lib/api/queries";
import type { ApiClient, KnowledgeBase } from "@/lib/api/types";
import { ApiKeyTable } from "./api-key-table";
import { CreateApiKeyDialog } from "./create-api-key-dialog";
import { useApiClients } from "./use-api-clients";

export function ApiKeyManager() {
  const controller = useApiClients();
  const kbs = useQuery(apiQueries.knowledgeBases());
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState<{ name: string; key: string } | null>(null);
  const [revoking, setRevoking] = useState<ApiClient | null>(null);

  const knowledgeBases: KnowledgeBase[] = kbs.data ?? [];
  const kbNames = new Map(knowledgeBases.map((kb) => [kb.id, kb.name]));

  const create = async (body: { name: string; kb_ids: string[] }) => {
    const result = await controller.create(body);
    setCreated({ name: result.name, key: result.key });
  };

  const confirmRevoke = async () => {
    if (revoking === null) return;
    try {
      await controller.revoke(revoking.id);
      setRevoking(null);
    } catch {
      // The controller surfaces the error message below the table.
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">
          API keys grant programmatic access to the knowledge bases you select.
        </p>
        <Button type="button" onClick={() => setCreating(true)}>
          Create API key
        </Button>
      </div>

      {controller.message !== null && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {controller.message}
        </p>
      )}

      {created !== null && (
        <Card className="border-success">
          <CardHeader>
            <CardTitle>API key created</CardTitle>
            <CardDescription>
              Copy this key now for {created.name}. It will not be shown again.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <code className="block break-all rounded-md bg-muted px-3 py-2 font-mono text-sm">
              {created.key}
            </code>
            <div className="flex gap-2">
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => void navigator.clipboard?.writeText(created.key)}
              >
                Copy
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => setCreated(null)}>
                Dismiss
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {controller.isLoading ? (
        <LoadingState label="Loading API clients…" />
      ) : controller.error !== null ? (
        <ErrorState description={controller.error}>
          <Button onClick={() => void controller.refresh()}>Retry</Button>
        </ErrorState>
      ) : controller.items.length === 0 ? (
        <EmptyState
          title="No API keys"
          description="Create a key to let an integration query selected knowledge bases."
        />
      ) : (
        <Card>
          <ApiKeyTable
            items={controller.items}
            kbNames={kbNames}
            mutating={controller.mutating}
            onRevoke={setRevoking}
          />
        </Card>
      )}

      <CreateApiKeyDialog
        open={creating}
        onOpenChange={setCreating}
        knowledgeBases={knowledgeBases}
        onCreate={create}
      />

      <Dialog open={revoking !== null} onOpenChange={(open) => !open && setRevoking(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Revoke API key</DialogTitle>
            <DialogDescription>
              {revoking?.name ?? "This key"} will stop working immediately. This cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setRevoking(null)}>
              Cancel
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={controller.mutating}
              onClick={() => void confirmRevoke()}
            >
              Revoke
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
