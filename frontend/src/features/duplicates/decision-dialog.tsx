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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { DuplicateCandidate } from "@/lib/api/types";
import { duplicateDecisionSchema, type DuplicateDecisionFormValues } from "./schemas";

interface Props {
  candidate: DuplicateCandidate | null;
  onOpenChange: (open: boolean) => void;
  onDecide: (values: DuplicateDecisionFormValues) => Promise<void>;
}

export function DecisionDialog({ candidate, onOpenChange, onDecide }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const form = useForm<DuplicateDecisionFormValues>({
    resolver: zodResolver(duplicateDecisionSchema),
    defaultValues: { outcome: "APPROVED", note: "" },
  });

  const submit = form.handleSubmit(async (values) => {
    setFormError(null);
    try {
      await onDecide(values);
      onOpenChange(false);
    } catch {
      setFormError("The decision could not be saved. Please try again.");
    }
  });

  return (
    <Dialog open={candidate !== null} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Review duplicate</DialogTitle>
          <DialogDescription>
            {candidate?.source_title ?? "Source"} vs {candidate?.matched_title ?? "match"}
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
            <label htmlFor="duplicate-outcome" className="text-sm font-medium">
              Outcome
            </label>
            <Controller
              control={form.control}
              name="outcome"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="duplicate-outcome">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="APPROVED">Approve</SelectItem>
                    <SelectItem value="REJECTED">Reject</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>
          <div className="space-y-2">
            <label htmlFor="duplicate-note" className="text-sm font-medium">
              Note (optional)
            </label>
            <Textarea
              id="duplicate-note"
              rows={3}
              aria-invalid={form.formState.errors.note !== undefined}
              {...form.register("note")}
            />
            {form.formState.errors.note?.message !== undefined && (
              <p role="alert" className="text-sm text-destructive">
                {form.formState.errors.note.message}
              </p>
            )}
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? "Saving…" : "Save decision"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
