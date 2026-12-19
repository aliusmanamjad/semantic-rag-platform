"use client";

import { useState } from "react";
import { adminErrorMessage } from "@/features/admin/errors";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Pagination } from "@/components/layout/pagination";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useKnowledgeBases } from "@/features/knowledge-bases/use-knowledge-bases";
import type { User } from "@/lib/api/types";
import { UserAccessDialog } from "./user-access-dialog";
import { toUserPatch, type UserAccessFormValues } from "./schemas";
import { UserTable } from "./user-table";
import { useUsers } from "./use-users";

export function UserManager() {
  const [offset, setOffset] = useState(0);
  const controller = useUsers(offset);
  const knowledgeBases = useKnowledgeBases();
  const [editing, setEditing] = useState<User | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const save = async (values: UserAccessFormValues) => {
    if (editing === null) return;
    setActionError(null);
    setSaved(false);
    try {
      await controller.update(editing.id, toUserPatch(values));
      await controller.updateKbAccess(editing.id, values.kb_ids);
      setEditing(null);
      setSaved(true);
    } catch (cause: unknown) {
      setActionError(adminErrorMessage(cause, "update user access"));
      throw cause;
    }
  };

  if (controller.isLoading) return <LoadingState label="Loading users…" />;
  if (controller.error !== null) {
    return (
      <ErrorState description={controller.error}>
        <Button onClick={() => void controller.refresh()}>Retry</Button>
      </ErrorState>
    );
  }

  const alert = actionError ?? controller.message;

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Administrators cannot change their own role or deactivate their own account.
      </p>
      {alert !== null && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {alert}
        </p>
      )}
      {saved && (
        <p role="status" className="rounded-md border border-success px-3 py-2 text-sm">
          User access updated.
        </p>
      )}
      {controller.items.length === 0 ? (
        <EmptyState title="No users yet" description="No accounts are available to manage." />
      ) : (
        <Card>
          <UserTable
            items={controller.items}
            currentUserId={controller.currentUserId}
            onEdit={(user) => {
              setSaved(false);
              setEditing(user);
            }}
          />
        </Card>
      )}
      <Pagination
        total={controller.total}
        offset={controller.offset}
        limit={controller.limit}
        noun="user"
        onOffsetChange={setOffset}
      />
      {editing !== null && (
        <UserAccessDialog
          key={`user-${editing.id}`}
          open={true}
          onOpenChange={(open) => {
            if (!open) setEditing(null);
          }}
          initial={editing}
          knowledgeBases={knowledgeBases.items}
          onSave={save}
        />
      )}
    </div>
  );
}
