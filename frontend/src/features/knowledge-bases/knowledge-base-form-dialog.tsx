"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { Controller, useForm } from "react-hook-form";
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { KnowledgeBase } from "@/lib/api/types";
import { knowledgeBaseSchema, type KnowledgeBaseFormValues } from "./schemas";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initial?: KnowledgeBase | null;
  onSave: (values: KnowledgeBaseFormValues) => Promise<void>;
}

export function KnowledgeBaseFormDialog({ open, onOpenChange, initial, onSave }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const form = useForm<KnowledgeBaseFormValues>({
    resolver: zodResolver(knowledgeBaseSchema),
    defaultValues: {
      name: initial?.name ?? "",
      description: initial?.description ?? "",
      access_level: initial?.access_level ?? "private",
    },
  });

  const submit = form.handleSubmit(async (values) => {
    setFormError(null);
    try {
      await onSave(values);
      onOpenChange(false);
    } catch {
      setFormError("The knowledge base could not be saved. Please try again.");
    }
  });

  const nameError = form.formState.errors.name?.message;
  const descriptionError = form.formState.errors.description?.message;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            {initial === undefined || initial === null
              ? "New knowledge base"
              : "Edit knowledge base"}
          </DialogTitle>
          <DialogDescription>
            Access level controls who can retrieve from this KB.
          </DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit} noValidate>
          {formError !== null && (
            <p
              role="alert"
              className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
            >
              {formError}
            </p>
          )}
          <div className="space-y-2">
            <Label htmlFor="kb-name">Name</Label>
            <Input id="kb-name" aria-invalid={nameError !== undefined} {...form.register("name")} />
            {nameError !== undefined && (
              <p role="alert" className="text-sm text-destructive">
                {nameError}
              </p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="kb-description">Description</Label>
            <Textarea
              id="kb-description"
              rows={3}
              aria-invalid={descriptionError !== undefined}
              {...form.register("description")}
            />
            {descriptionError !== undefined && (
              <p role="alert" className="text-sm text-destructive">
                {descriptionError}
              </p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="kb-access-level">Access level</Label>
            <Controller
              control={form.control}
              name="access_level"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="kb-access-level">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="private">Private</SelectItem>
                    <SelectItem value="authenticated">Authenticated</SelectItem>
                    <SelectItem value="public">Public</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? "Saving…" : "Save"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
