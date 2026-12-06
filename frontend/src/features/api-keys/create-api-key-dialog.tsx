"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { z } from "zod";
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
import type { ApiClientWrite, KnowledgeBase } from "@/lib/api/types";

const schema = z.object({
  name: z.string().trim().min(2, "Use at least 2 characters.").max(100),
  kb_ids: z.array(z.string()).min(1, "Select at least one knowledge base."),
});

type FormValues = z.infer<typeof schema>;

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  knowledgeBases: KnowledgeBase[];
  onCreate: (body: ApiClientWrite) => Promise<void>;
}

export function CreateApiKeyDialog({ open, onOpenChange, knowledgeBases, onCreate }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { name: "", kb_ids: [] },
  });

  const submit = form.handleSubmit(async (values) => {
    setFormError(null);
    try {
      await onCreate({ name: values.name.trim(), kb_ids: values.kb_ids });
      form.reset({ name: "", kb_ids: [] });
      onOpenChange(false);
    } catch {
      setFormError("The API key could not be created. Please try again.");
    }
  });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create API key</DialogTitle>
          <DialogDescription>
            The key is shown once after creation and is stored only as a hash.
          </DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit} noValidate>
          {(formError ?? form.formState.errors.kb_ids?.message) !== undefined && (
            <p
              role="alert"
              className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
            >
              {formError ?? form.formState.errors.kb_ids?.message}
            </p>
          )}
          <div className="space-y-2">
            <Label htmlFor="api-key-name">Name</Label>
            <Input id="api-key-name" {...form.register("name")} placeholder="Analytics service" />
            {form.formState.errors.name !== undefined && (
              <p className="text-sm text-destructive">{form.formState.errors.name.message}</p>
            )}
          </div>
          <div className="space-y-2">
            <Label>Knowledge bases</Label>
            <Controller
              control={form.control}
              name="kb_ids"
              render={({ field }) => (
                <div className="max-h-48 space-y-1 overflow-y-auto rounded-md border p-2">
                  {knowledgeBases.length === 0 ? (
                    <p className="text-sm text-muted-foreground">No knowledge bases exist yet.</p>
                  ) : (
                    knowledgeBases.map((kb) => {
                      const checked = field.value.includes(kb.id);
                      return (
                        <label
                          key={kb.id}
                          className="flex items-center gap-2 rounded px-2 py-1 text-sm hover:bg-muted"
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={(event) => {
                              field.onChange(
                                event.target.checked
                                  ? [...field.value, kb.id]
                                  : field.value.filter((id) => id !== kb.id),
                              );
                            }}
                          />
                          <span>{kb.name}</span>
                        </label>
                      );
                    })
                  )}
                </div>
              )}
            />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? "Creating…" : "Create key"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
