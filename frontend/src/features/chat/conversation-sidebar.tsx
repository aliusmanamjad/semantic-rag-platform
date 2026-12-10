"use client";

import { MoreHorizontal, PanelLeftClose, PanelLeftOpen, Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import type { Conversation } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { conversationErrorMessage } from "./errors";
import { RenameConversationDialog } from "./rename-conversation-dialog";
import type { ConversationsController } from "./use-conversations";

interface ConversationSidebarProps {
  controller: ConversationsController;
  selectedId: string | null;
  onSelect: (id: string) => void;
  onCreated: (id: string) => void;
}

export function ConversationSidebar({
  controller,
  selectedId,
  onSelect,
  onCreated,
}: ConversationSidebarProps) {
  const [open, setOpen] = useState(true);
  const [renaming, setRenaming] = useState<Conversation | null>(null);
  const [deleting, setDeleting] = useState<Conversation | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const create = async () => {
    setBusy(true);
    setError(null);
    try {
      const conversation = await controller.create();
      onCreated(conversation.id);
    } catch (cause: unknown) {
      setError(conversationErrorMessage(cause, "create"));
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (deleting === null) return;
    setBusy(true);
    setError(null);
    try {
      await controller.remove(deleting.id);
      if (selectedId === deleting.id) onSelect("");
      setDeleting(null);
    } catch (cause: unknown) {
      setError(conversationErrorMessage(cause, "delete"));
    } finally {
      setBusy(false);
    }
  };

  const messageLabel = (count: number) => `${count} ${count === 1 ? "message" : "messages"}`;

  return (
    <nav aria-label="Conversations" className="space-y-2">
      <div className="flex gap-2">
        <Button type="button" size="sm" onClick={() => void create()} disabled={busy}>
          <Plus className="size-4" aria-hidden="true" />
          New chat
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          aria-expanded={open}
          aria-controls="conversation-list"
          onClick={() => setOpen((value) => !value)}
        >
          {open ? (
            <PanelLeftClose className="size-4" aria-hidden="true" />
          ) : (
            <PanelLeftOpen className="size-4" aria-hidden="true" />
          )}
          <span className="sr-only">{open ? "Hide conversations" : "Show conversations"}</span>
        </Button>
      </div>
      {error !== null && (
        <p role="alert" className="text-xs text-destructive">
          {error}
        </p>
      )}
      <div
        id="conversation-list"
        className={cn(
          "max-h-[60vh] space-y-1 overflow-y-auto rounded-card border bg-card p-2",
          !open && "hidden",
        )}
      >
        {controller.error !== null && (
          <p role="alert" className="px-2 py-1 text-xs text-destructive">
            {controller.error}
          </p>
        )}
        {controller.isLoading && (
          <p className="px-2 py-1 text-xs text-muted-foreground">Loading…</p>
        )}
        {!controller.isLoading &&
          controller.conversations.map((conversation) => (
            <div key={conversation.id} className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => onSelect(conversation.id)}
                aria-current={selectedId === conversation.id ? "true" : undefined}
                className={cn(
                  "min-w-0 flex-1 rounded-md px-2 py-2 text-left text-sm hover:bg-muted",
                  selectedId === conversation.id && "bg-accent text-accent-foreground",
                )}
              >
                <span className="block truncate">{conversation.title}</span>
                <span className="block text-xs text-secondary-foreground">
                  {messageLabel(conversation.message_count)}
                </span>
              </button>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Actions for ${conversation.title}`}
                  >
                    <MoreHorizontal className="size-4" aria-hidden="true" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem onSelect={() => setRenaming(conversation)}>
                    <Pencil className="size-4" aria-hidden="true" />
                    Rename
                  </DropdownMenuItem>
                  <DropdownMenuItem onSelect={() => setDeleting(conversation)}>
                    <Trash2 className="size-4" aria-hidden="true" />
                    Delete
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          ))}
        {!controller.isLoading && controller.conversations.length === 0 && (
          <p className="px-2 py-2 text-xs text-muted-foreground">
            No conversations yet. Start a new chat.
          </p>
        )}
      </div>
      <RenameConversationDialog
        conversation={renaming}
        onOpenChange={(value) => {
          if (!value) setRenaming(null);
        }}
        onSave={(title) => {
          if (renaming === null) return Promise.resolve();
          return controller.rename(renaming.id, title);
        }}
      />
      <Dialog
        open={deleting !== null}
        onOpenChange={(value) => {
          if (!value) setDeleting(null);
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete conversation?</DialogTitle>
            <DialogDescription>
              This removes “{deleting?.title ?? ""}”. It cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setDeleting(null)}>
              Cancel
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={busy}
              onClick={() => void remove()}
            >
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </nav>
  );
}
