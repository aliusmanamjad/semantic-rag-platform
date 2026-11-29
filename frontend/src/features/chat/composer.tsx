"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Send, Square } from "lucide-react";
import type { KeyboardEvent } from "react";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { questionSchema, type QuestionValues } from "./schemas";

interface ComposerProps {
  streaming: boolean;
  disabled?: boolean;
  onSubmit: (question: string) => Promise<void> | void;
  onStop: () => void;
}

export function Composer({ streaming, disabled = false, onSubmit, onStop }: ComposerProps) {
  const form = useForm<QuestionValues>({
    resolver: zodResolver(questionSchema),
    defaultValues: { question: "" },
  });

  const submit = form.handleSubmit(async ({ question }) => {
    await onSubmit(question);
    form.reset();
  });

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    void submit();
  };

  const questionError = form.formState.errors.question?.message;
  const blocked = streaming || disabled;

  return (
    <form className="space-y-2" onSubmit={(event) => void submit(event)} noValidate>
      <Label htmlFor="chat-question" className="sr-only">
        Question
      </Label>
      <Textarea
        id="chat-question"
        placeholder="Ask a question about your documents…"
        disabled={blocked}
        aria-invalid={questionError !== undefined}
        aria-describedby={questionError !== undefined ? "chat-question-error" : undefined}
        onKeyDown={onKeyDown}
        {...form.register("question")}
      />
      {questionError !== undefined && (
        <p id="chat-question-error" role="alert" className="text-sm text-destructive">
          {questionError}
        </p>
      )}
      <div className="flex justify-end gap-2">
        {streaming && (
          <Button type="button" variant="outline" onClick={onStop}>
            <Square className="size-4" aria-hidden="true" />
            Stop answer
          </Button>
        )}
        <Button type="submit" disabled={blocked}>
          <Send className="size-4" aria-hidden="true" />
          {streaming ? "Generating…" : "Send question"}
        </Button>
      </div>
    </form>
  );
}
