"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { Conversation } from "@/lib/api/types";
import { conversationErrorMessage } from "./errors";
import { conversationTitleSchema, type ConversationTitleValues } from "./schemas";

interface RenameConversationDialogProps {
  conversation: Conversation | null;
  onOpenChange: (open: boolean) => void;
  onSave: (title: string) => Promise<void>;
}

export function RenameConversationDialog({
  conversation,
  onOpenChange,
  onSave,
}: RenameConversationDialogProps) {
  const [error, setError] = useState<string | null>(null);
  const form = useForm<ConversationTitleValues>({
    resolver: zodResolver(conversationTitleSchema),
    defaultValues: { title: "" },
  });

  useEffect(() => {
    if (conversation !== null) form.reset({ title: conversation.title });
  }, [conversation, form]);

  const submit = form.handleSubmit(async ({ title }) => {
    setError(null);
    try {
      await onSave(title);
      onOpenChange(false);
    } catch (cause: unknown) {
      setError(conversationErrorMessage(cause, "rename"));
    }
  });

  const titleError = form.formState.errors.title?.message;

  return (
    <Dialog open={conversation !== null} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Rename conversation</DialogTitle>
          <DialogDescription>Give this conversation a clearer title.</DialogDescription>
        </DialogHeader>
        <form className="space-y-3" onSubmit={(event) => void submit(event)} noValidate>
          {error !== null && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
          <div className="space-y-2">
            <Label htmlFor="conversation-title">Title</Label>
            <Input
              id="conversation-title"
              disabled={form.formState.isSubmitting}
              aria-invalid={titleError !== undefined}
              aria-describedby={titleError !== undefined ? "conversation-title-error" : undefined}
              {...form.register("title")}
            />
            {titleError !== undefined && (
              <p id="conversation-title-error" role="alert" className="text-sm text-destructive">
                {titleError}
              </p>
            )}
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              Save title
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
