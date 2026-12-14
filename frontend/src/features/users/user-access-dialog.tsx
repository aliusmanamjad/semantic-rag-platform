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
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { User } from "@/lib/api/types";
import { userAccessSchema, type UserAccessFormValues } from "./schemas";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initial: User;
  onSave: (values: UserAccessFormValues) => Promise<void>;
}

export function UserAccessDialog({ open, onOpenChange, initial, onSave }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const form = useForm<UserAccessFormValues>({
    resolver: zodResolver(userAccessSchema),
    defaultValues: {
      role: initial.role,
      status: initial.is_active ? "active" : "inactive",
    },
  });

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
