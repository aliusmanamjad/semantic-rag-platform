"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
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
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { LlmModel } from "@/lib/api/types";
import { llmModelSchema, type LlmModelFormValues } from "./schemas";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initial?: LlmModel;
  onSave: (values: LlmModelFormValues) => Promise<void>;
}

export function LlmModelDialog({ open, onOpenChange, initial, onSave }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const form = useForm<LlmModelFormValues>({
    resolver: zodResolver(llmModelSchema),
    defaultValues: initial
      ? {
          label: initial.label,
          kind: initial.kind,
          model: initial.model,
          base_url: initial.base_url,
          api_key: "",
        }
      : { label: "", kind: "local", model: "", base_url: "", api_key: "" },
  });
  const kind = useWatch({ control: form.control, name: "kind" });

  const submit = form.handleSubmit(async (values) => {
    setFormError(null);
    try {
      await onSave(values);
      onOpenChange(false);
    } catch {
      setFormError("The language model could not be saved. Please try again.");
    }
  });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{initial ? "Edit language model" : "Add language model"}</DialogTitle>
          <DialogDescription>
            Local endpoints usually need no key; cloud endpoints need a base URL and usually an API
            key. Keys are stored by the API and never returned to the browser.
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
            <Label htmlFor="llm-kind">Where does the model run?</Label>
            <Controller
              control={form.control}
              name="kind"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="llm-kind">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="local">Local (Ollama or similar)</SelectItem>
                    <SelectItem value="cloud">Cloud provider</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="llm-label">Label</Label>
            <Input id="llm-label" placeholder="Local Qwen" {...form.register("label")} />
            {form.formState.errors.label?.message && (
              <p className="text-xs text-destructive">{form.formState.errors.label.message}</p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="llm-model">Model name</Label>
            <Input
              id="llm-model"
              placeholder="e.g. qwen3.5:9b-q4_k_m"
              {...form.register("model")}
            />
            {form.formState.errors.model?.message && (
              <p className="text-xs text-destructive">{form.formState.errors.model.message}</p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="llm-base-url">Base URL</Label>
            <Input
              id="llm-base-url"
              placeholder={
                kind === "local" ? "http://localhost:11434/v1 (default)" : "https://provider/v1"
              }
              {...form.register("base_url")}
            />
            {form.formState.errors.base_url?.message && (
              <p className="text-xs text-destructive">{form.formState.errors.base_url.message}</p>
            )}
          </div>
          {kind === "cloud" && (
            <div className="space-y-2">
              <Label htmlFor="llm-api-key">API key</Label>
              <Input
                id="llm-api-key"
                type="password"
                autoComplete="off"
                placeholder={initial?.has_api_key ? "Leave blank to keep the current key" : "sk-…"}
                {...form.register("api_key")}
              />
            </div>
          )}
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
