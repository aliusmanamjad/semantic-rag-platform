"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState, type DragEvent } from "react";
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
import type { KnowledgeBase } from "@/lib/api/types";
import { uploadSchema, type UploadFormValues } from "./schemas";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  knowledgeBases: KnowledgeBase[];
  onUpload: (file: File, kbId: string) => Promise<void>;
}

export function UploadDialog({ open, onOpenChange, knowledgeBases, onUpload }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const form = useForm<UploadFormValues>({
    resolver: zodResolver(uploadSchema),
    defaultValues: { kb_id: knowledgeBases[0]?.id ?? "", file: undefined },
  });

  const submit = form.handleSubmit(async (values) => {
    setFormError(null);
    try {
      await onUpload(values.file, values.kb_id);
      onOpenChange(false);
    } catch {
      setFormError("The upload could not be accepted. Please try again.");
    }
  });

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    const dropped = event.dataTransfer.files[0];
    if (dropped !== undefined) form.setValue("file", dropped, { shouldValidate: true });
  };

  const fileError = form.formState.errors.file?.message;
  const kbError = form.formState.errors.kb_id?.message;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Upload document</DialogTitle>
          <DialogDescription>
            PDF only. Acceptance starts processing; the document is not indexed until the backend
            confirms it.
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
            <Label htmlFor="upload-kb">Knowledge base</Label>
            <Controller
              control={form.control}
              name="kb_id"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="upload-kb">
                    <SelectValue placeholder="Choose a knowledge base" />
                  </SelectTrigger>
                  <SelectContent>
                    {knowledgeBases.map((item) => (
                      <SelectItem key={item.id} value={item.id}>
                        {item.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            />
            {kbError !== undefined && (
              <p role="alert" className="text-sm text-destructive">
                {kbError}
              </p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="upload-file">PDF file</Label>
            <Controller
              control={form.control}
              name="file"
              render={({ field }) => (
                <Input
                  id="upload-file"
                  type="file"
                  accept=".pdf"
                  aria-invalid={fileError !== undefined}
                  onChange={(event) => field.onChange(event.target.files?.[0])}
                />
              )}
            />
            <div
              data-testid="upload-dropzone"
              onDragOver={(event) => event.preventDefault()}
              onDrop={onDrop}
              className="rounded-md border border-dashed px-3 py-4 text-center text-xs text-muted-foreground"
            >
              Drop a PDF here, or choose a file above.
            </div>
            {fileError !== undefined && (
              <p role="alert" className="text-sm text-destructive">
                {fileError}
              </p>
            )}
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? "Uploading…" : "Upload"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
