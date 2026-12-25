import { Check, Copy, Sparkles, UserRound } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { AnswerContent } from "./answer-content";
import { stripCitations } from "./answer-format";
import { MessageFeedback } from "./message-feedback";
import { SourceList } from "./source-list";
import type { ChatMessageView } from "./types";

const evidenceLabels = {
  GROUNDED: "Grounded",
  UNCERTAIN: "Uncertain",
  NO_EVIDENCE: "No evidence",
} as const;

const confidenceLabels = {
  HIGH: "High",
  MEDIUM: "Medium",
  LOW: "Low",
} as const;

const confidenceVariants = {
  HIGH: "success",
  MEDIUM: "warning",
  LOW: "destructive",
} as const;

export function MessageBubble({
  message,
  question,
  feedbackMode,
}: {
  message: ChatMessageView;
  question?: string;
  feedbackMode?: "authenticated" | "public";
}) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const isAssistant = message.role === "assistant";
  const Icon = isAssistant ? Sparkles : UserRound;
  // The API keeps [chunk-uuid] markers for provenance; readers get clean prose
  // and the grouped sources below the answer.
  const shown = isAssistant ? stripCitations(message.content) : message.content;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(shown);
      setCopied(true);
      setCopyError(false);
    } catch {
      setCopyError(true);
    }
  };

  return (
    <div className={cn("flex gap-3", !isAssistant && "flex-row-reverse")}>
      <span
        aria-hidden="true"
        className={cn(
          "mt-1 flex size-8 shrink-0 items-center justify-center rounded-full",
          isAssistant ? "bg-accent text-accent-foreground" : "bg-primary text-primary-foreground",
        )}
      >
        <Icon className="size-4" />
      </span>
      <article
        className={cn(
          "min-w-0 rounded-card border p-4",
          isAssistant
            ? "flex-1 bg-card"
            : "max-w-[85%] border-primary bg-primary text-primary-foreground",
          message.status === "incomplete" && "border-warning",
        )}
        aria-label={`${isAssistant ? "Assistant" : "User"} message`}
      >
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span
            className={cn(
              "text-xs font-semibold uppercase tracking-wide",
              isAssistant ? "text-muted-foreground" : "text-primary-foreground",
            )}
          >
            {isAssistant ? "Assistant" : "You"}
          </span>
          {message.evidenceLevel !== undefined && (
            <Badge variant={message.evidenceLevel === "GROUNDED" ? "success" : "warning"}>
              {evidenceLabels[message.evidenceLevel]}
            </Badge>
          )}
          {message.confidence !== undefined && (
            <Badge
              data-confidence={message.confidence}
              variant={confidenceVariants[message.confidence]}
            >
              Confidence: {confidenceLabels[message.confidence]}
            </Badge>
          )}
          {message.status === "streaming" && (
            <span className="text-xs text-muted-foreground">Generating…</span>
          )}
          {message.status === "incomplete" && (
            <span className="text-xs text-muted-foreground">Incomplete answer</span>
          )}
        </div>
        {isAssistant ? (
          <AnswerContent content={message.content} />
        ) : (
          <p className="whitespace-pre-wrap text-sm">{shown}</p>
        )}
        <SourceList sources={message.sources} />
        {isAssistant && message.status === "complete" && question !== undefined && (
          <MessageFeedback
            mode={feedbackMode ?? "authenticated"}
            messageRef={message.id}
            question={question}
            answer={message.content}
          />
        )}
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
    </div>
  );
}
