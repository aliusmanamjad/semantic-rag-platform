"use client";

import { useQuery } from "@tanstack/react-query";
import { HelpCircle } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { apiQueries } from "@/lib/api/queries";

export function FaqList() {
  const query = useQuery(apiQueries.faqs());

  if (query.isPending) return <LoadingState label="Loading frequently asked questions…" />;
  if (query.error !== null) {
    return (
      <ErrorState description="The FAQ list could not be loaded.">
        <Button onClick={() => void query.refetch()}>Retry</Button>
      </ErrorState>
    );
  }
  if (query.data.length === 0) {
    return (
      <EmptyState
        title="No FAQs yet"
        description="Questions asked three or more times are collected here automatically."
      />
    );
  }

  return (
    <ul className="space-y-3">
      {query.data.map((item) => (
        <li key={item.id}>
          <details className="group rounded-card border bg-card p-4">
            <summary className="flex cursor-pointer list-none items-start justify-between gap-3">
              <span className="flex items-start gap-2 text-sm font-medium">
                <HelpCircle className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden="true" />
                {item.question}
              </span>
              <span className="flex shrink-0 items-center gap-2">
                <Badge variant="secondary">asked {item.hit_count}×</Badge>
                <span className="text-xs text-muted-foreground group-open:hidden">Show</span>
                <span className="hidden text-xs text-muted-foreground group-open:inline">Hide</span>
              </span>
            </summary>
            <p className="mt-3 whitespace-pre-wrap border-t pt-3 text-sm text-muted-foreground">
              {item.answer}
            </p>
          </details>
        </li>
      ))}
    </ul>
  );
}
