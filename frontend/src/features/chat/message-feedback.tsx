"use client";

import { ThumbsDown, ThumbsUp } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { recordFeedback, recordUatFeedback } from "@/lib/api/mutations";
import type { FeedbackWrite, UatFeedbackWrite } from "@/lib/api/types";
import { cn } from "@/lib/utils";

interface Props {
  mode: "authenticated" | "public";
  messageRef: string;
  question: string;
  answer: string;
}

type Verdict = "approved" | "disapproved";

export function MessageFeedback({ mode, messageRef, question, answer }: Props) {
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [comment, setComment] = useState("");
  const [saved, setSaved] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (question.trim() === "" || answer.trim() === "") return null;

  const save = async () => {
    if (verdict === null) return;
    setPending(true);
    setError(null);
    const trimmed = comment.trim() === "" ? null : comment.trim();
    try {
      if (mode === "public") {
        const body: UatFeedbackWrite = { message_ref: messageRef, verdict, comment: trimmed };
        await recordUatFeedback(body);
      } else {
        const body: FeedbackWrite = { message_ref: messageRef, question, answer, verdict, comment: trimmed };
        await recordFeedback(body);
      }
      setSaved(true);
    } catch {
      setError("Feedback could not be saved. Please try again.");
    } finally {
      setPending(false);
    }
  };

  if (saved) {
    return (
      <p role="status" className="mt-3 text-xs text-muted-foreground">
        Thanks - your verdict was saved for UAT review.
      </p>
    );
  }

  return (
    <div className="mt-3 space-y-2 border-t pt-3">
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <span>Was this answer helpful?</span>
        <Button
          type="button"
          size="sm"
          variant={verdict === "approved" ? "secondary" : "ghost"}
          aria-pressed={verdict === "approved"}
          aria-label="Approve this answer"
          onClick={() => setVerdict("approved")}
        >
          <ThumbsUp className={cn("size-4", verdict === "approved" && "text-success")} />
        </Button>
        <Button
          type="button"
          size="sm"
          variant={verdict === "disapproved" ? "secondary" : "ghost"}
          aria-pressed={verdict === "disapproved"}
          aria-label="Disapprove this answer"
          onClick={() => setVerdict("disapproved")}
        >
          <ThumbsDown className={cn("size-4", verdict === "disapproved" && "text-destructive")} />
        </Button>
      </div>
      {verdict !== null && (
        <div className="space-y-2">
          <textarea
            className="min-h-16 w-full rounded-md border bg-background px-3 py-2 text-sm"
            placeholder="Optional comment for the UAT record…"
            maxLength={2000}
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            aria-label="Feedback comment"
          />
          {error !== null && (
            <p role="alert" className="text-xs text-destructive">
              {error}
            </p>
          )}
          <Button type="button" size="sm" disabled={pending} onClick={() => void save()}>
            {pending ? "Saving…" : "Save feedback"}
          </Button>
        </div>
      )}
    </div>
  );
}
