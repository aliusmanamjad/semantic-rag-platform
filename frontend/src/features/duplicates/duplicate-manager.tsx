"use client";

import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { adminErrorMessage } from "@/features/admin/errors";
import type { DuplicateCandidate } from "@/lib/api/types";
import { DecisionDialog } from "./decision-dialog";
import { DecisionHistoryDialog } from "./decision-history-dialog";
import { DuplicateTable } from "./duplicate-table";
import type { DuplicateDecisionFormValues } from "./schemas";
import { useDuplicates, type DuplicateFilters } from "./use-duplicates";

const PAGE_SIZE = 20;
const statuses = ["PENDING", "APPROVED", "REJECTED"] as const;

export function DuplicateManager({ basePath = "/admin" }: { basePath?: string }) {
  const [filters, setFilters] = useState<DuplicateFilters>({ limit: PAGE_SIZE, offset: 0 });
  const [deciding, setDeciding] = useState<DuplicateCandidate | null>(null);
  const [history, setHistory] = useState<DuplicateCandidate | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const controller = useDuplicates(filters);

  if (controller.isLoading) return <LoadingState label="Loading duplicate candidates…" />;
  if (controller.error !== null) {
    return (
      <ErrorState
        title="Duplicate review unavailable"
        description={controller.error}
        requestId={controller.errorDetails}
      >
        <Button type="button" onClick={() => void controller.refresh()}>
          Retry
        </Button>
      </ErrorState>
    );
  }

  const changeStatus = (value: string) => {
    setFilters({
      limit: PAGE_SIZE,
      offset: 0,
      status: value === "all" ? undefined : (value as DuplicateFilters["status"]),
    });
    setActionError(null);
  };

  const submitDecision = async (values: DuplicateDecisionFormValues) => {
    if (deciding === null) return;
    try {
      await controller.decide(deciding.id, {
        outcome: values.outcome,
        note: values.note === undefined || values.note === "" ? null : values.note,
      });
      setActionError(null);
    } catch (cause: unknown) {
      setActionError(adminErrorMessage(cause, "save the decision"));
      throw cause;
    }
  };

  const hasPrevious = controller.offset > 0;
  const hasNext = controller.offset + controller.items.length < controller.total;
  return (
    <div className="space-y-4">
      {(actionError !== null || controller.message !== null) && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {actionError ?? controller.message}
        </p>
      )}
      <Card className="flex flex-wrap items-end gap-4 p-4">
        <div className="w-56 space-y-2">
          <Label htmlFor="duplicate-status-filter">Status</Label>
          <Select value={filters.status ?? "all"} onValueChange={changeStatus}>
            <SelectTrigger id="duplicate-status-filter">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All statuses</SelectItem>
              {statuses.map((status) => (
                <SelectItem key={status} value={status}>
                  {status}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <Button type="button" variant="outline" onClick={() => void controller.refresh()}>
          Refresh
        </Button>
      </Card>
      {controller.items.length === 0 ? (
        <EmptyState
          title="No candidates found"
          description="No duplicate candidates match this status filter."
        />
      ) : (
        <Card>
          <DuplicateTable
            items={controller.items}
            basePath={basePath}
            onDecide={setDeciding}
            onHistory={setHistory}
          />
        </Card>
      )}
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>{controller.total} candidate(s)</span>
        <div className="flex gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={!hasPrevious}
            onClick={() =>
              setFilters({ ...filters, offset: Math.max(0, controller.offset - PAGE_SIZE) })
            }
          >
            Previous
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={!hasNext}
            onClick={() => setFilters({ ...filters, offset: controller.offset + PAGE_SIZE })}
          >
            Next
          </Button>
        </div>
      </div>
      <DecisionDialog
        key={deciding?.id ?? "closed"}
        candidate={deciding}
        onOpenChange={(open) => {
          if (!open) setDeciding(null);
        }}
        onDecide={submitDecision}
      />
      <DecisionHistoryDialog
        candidate={history}
        onOpenChange={(open) => {
          if (!open) setHistory(null);
        }}
      />
    </div>
  );
}
