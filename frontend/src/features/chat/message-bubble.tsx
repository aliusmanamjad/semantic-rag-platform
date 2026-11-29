"use client";

import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { SourceChips } from "./source-chips";
import type { ChatMessageView } from "./types";

const evidenceLabels = {
  GROUNDED: "Grounded",
  UNCERTAIN: "Uncertain",
  NO_EVIDENCE: "No evidence",
} as const;

export function MessageBubble({ message }: { message: ChatMessageView }) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const isAssistant = message.role === "assistant";

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setCopyError(false);
    } catch {
      setCopyError(true);
    }
  };

  return (
    <article
      className={cn(
        "rounded-card border p-4",
        isAssistant ? "bg-card" : "bg-muted/40",
        message.status === "incomplete" && "border-warning",
      )}
      aria-label={`${isAssistant ? "Assistant" : "User"} message`}
    >
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          {isAssistant ? "Assistant" : "You"}
        </span>
        {message.evidenceLevel !== undefined && (
          <Badge variant={message.evidenceLevel === "GROUNDED" ? "success" : "warning"}>
            {evidenceLabels[message.evidenceLevel]}
          </Badge>
        )}
        {message.status === "streaming" && (
          <span className="text-xs text-muted-foreground">Generating…</span>
        )}
        {message.status === "incomplete" && (
          <span className="text-xs text-muted-foreground">Incomplete answer</span>
        )}
      </div>
      <p className="whitespace-pre-wrap text-sm">{message.content}</p>
      <div className="mt-3">
        <SourceChips sources={message.sources} />
      </div>
      {isAssistant && message.status === "complete" && message.content.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => void copy()}
            aria-label={copied ? "Copied" : "Copy answer"}
          >
            {copied ? <Check className="size-4" /> : <Copy className="size-4" />}
            {copied ? "Copied" : "Copy answer"}
          </Button>
          {copyError && (
            <span role="alert" className="text-xs text-destructive">
              Copy unavailable in this browser.
            </span>
          )}
        </div>
      )}
    </article>
  );
}
