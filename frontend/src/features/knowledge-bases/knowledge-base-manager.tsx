"use client";

import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import type { KnowledgeBase } from "@/lib/api/types";
import { adminErrorMessage } from "@/features/admin/errors";
import { KnowledgeBaseFormDialog } from "./knowledge-base-form-dialog";
import { KnowledgeBaseTable } from "./knowledge-base-table";
import { useKnowledgeBases } from "./use-knowledge-bases";
import type { KnowledgeBaseFormValues } from "./schemas";

export function KnowledgeBaseManager() {
  const controller = useKnowledgeBases();
  const [editing, setEditing] = useState<KnowledgeBase | null | undefined>(undefined);
  const [deleting, setDeleting] = useState<KnowledgeBase | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const save = async (values: KnowledgeBaseFormValues) => {
    const body = {
      name: values.name,
      description: values.description ?? null,
      access_level: values.access_level,
    };
    try {
      if (editing === undefined || editing === null) await controller.create(body);
      else await controller.update(editing.id, body);
      setActionError(null);
    } catch (cause: unknown) {
      setActionError(adminErrorMessage(cause, "save the knowledge base"));
      throw cause;
    }
  };

  const confirmDelete = async () => {
    if (deleting === null) return;
    try {
      await controller.remove(deleting.id);
      setDeleting(null);
      setActionError(null);
    } catch (cause: unknown) {
      setActionError(adminErrorMessage(cause, "delete the knowledge base"));
    }
  };

  if (controller.isLoading) return <LoadingState label="Loading knowledge bases…" />;
  if (controller.error !== null) {
    return (
      <ErrorState description={controller.error}>
        <Button onClick={() => void controller.refresh()}>Retry</Button>
      </ErrorState>
    );
  }

  return (
    <div className="space-y-4">
      {(actionError !== null || controller.message !== null) && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {actionError ?? controller.message}
        </p>
      )}
      <div className="flex justify-end">
        <Button type="button" onClick={() => setEditing(null)}>
          New knowledge base
        </Button>
      </div>
      {controller.items.length === 0 ? (
        <EmptyState
          title="No knowledge bases yet"
          description="Create one to organize documents and access levels."
        >
          <Button type="button" onClick={() => setEditing(null)}>
            Create knowledge base
          </Button>
        </EmptyState>
      ) : (
        <Card>
          <KnowledgeBaseTable items={controller.items} onEdit={setEditing} onDelete={setDeleting} />
        </Card>
      )}
      <KnowledgeBaseFormDialog
        key={editing === undefined || editing === null ? "closed" : `kb-${editing.id}`}
        open={editing !== undefined}
        onOpenChange={(open) => {
          if (!open) setEditing(undefined);
        }}
        initial={editing}
        onSave={save}
      />
      <Dialog
        open={deleting !== null}
        onOpenChange={(open) => {
          if (!open) setDeleting(null);
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete knowledge base?</DialogTitle>
            <DialogDescription>
              {deleting?.name} will be removed. This cannot be undone in the UI.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setDeleting(null)}>
              Cancel
            </Button>
            <Button type="button" variant="destructive" onClick={() => void confirmDelete()}>
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
