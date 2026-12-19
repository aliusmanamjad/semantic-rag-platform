"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { apiQueries } from "@/lib/api/queries";
import type { KnowledgeBase, User } from "@/lib/api/types";
import { userAccessSchema, type UserAccessFormValues } from "./schemas";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initial: User;
  knowledgeBases: KnowledgeBase[];
  onSave: (values: UserAccessFormValues) => Promise<void>;
}

export function UserAccessDialog({ open, onOpenChange, initial, knowledgeBases, onSave }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const grants = useQuery(apiQueries.userKbAccess(initial.id));
  const form = useForm<UserAccessFormValues>({
    resolver: zodResolver(userAccessSchema),
    defaultValues: {
      role: initial.role,
      status: initial.is_active ? "active" : "inactive",
      kb_ids: [],
    },
  });

  useEffect(() => {
    if (grants.data !== undefined) {
      form.setValue("kb_ids", grants.data.kb_ids);
    }
  }, [grants.data, form]);

  const selectedKbIds = useWatch({ control: form.control, name: "kb_ids" });
  const toggleKb = (kbId: string) => {
    form.setValue(
      "kb_ids",
      selectedKbIds.includes(kbId)
        ? selectedKbIds.filter((id) => id !== kbId)
        : [...selectedKbIds, kbId],
    );
  };

  const submit = form.handleSubmit(async (values) => {
    setFormError(null);
    try {
      await onSave(values);
      onOpenChange(false);
    } catch {
      setFormError("User access could not be saved. Please try again.");
    }
  });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Edit user access</DialogTitle>
          <DialogDescription>
            Changes are stored by the API and recorded in the audit log.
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
          <p className="text-sm text-muted-foreground">{initial.email}</p>
          <div className="space-y-2">
            <Label htmlFor="user-role">Role</Label>
            <Controller
              control={form.control}
              name="role"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="user-role">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="user">User</SelectItem>
                    <SelectItem value="reviewer">Reviewer</SelectItem>
                    <SelectItem value="admin">Admin</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="user-status">Status</Label>
            <Controller
              control={form.control}
              name="status"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="user-status">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="active">Active</SelectItem>
                    <SelectItem value="inactive">Inactive</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>
          <div className="space-y-2">
            <Label>Knowledge bases</Label>
            <p className="text-xs text-muted-foreground">
              A user can only get answers from the knowledge bases granted here. Admins and
              reviewers keep access to every knowledge base.
            </p>
            {grants.isPending ? (
              <p className="text-sm text-muted-foreground">Loading knowledge bases…</p>
            ) : grants.error !== null ? (
              <p role="alert" className="text-sm text-destructive">
                Knowledge-base access could not be loaded.
              </p>
            ) : (
              <ul className="max-h-40 divide-y overflow-auto rounded-md border">
                {knowledgeBases.length === 0 ? (
                  <li className="px-3 py-2 text-sm text-muted-foreground">
                    No knowledge bases exist yet.
                  </li>
                ) : (
                  knowledgeBases.map((kb) => (
                    <li key={kb.id}>
                      <label className="flex cursor-pointer items-center gap-2 px-3 py-2 text-sm">
                        <input
                          type="checkbox"
                          className="size-4 accent-primary"
                          checked={selectedKbIds.includes(kb.id)}
                          onChange={() => toggleKb(kb.id)}
                        />
                        <span className="min-w-0 flex-1 truncate">{kb.name}</span>
                        <span className="text-xs text-muted-foreground">{kb.access_level}</span>
                      </label>
                    </li>
                  ))
                )}
              </ul>
            )}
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
