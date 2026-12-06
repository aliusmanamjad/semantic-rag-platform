"use client";

import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/layout/states";
import { Pagination } from "@/components/layout/pagination";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { AuditLogTable } from "./audit-log-table";
import { useAuditLogs, type AuditFilters } from "./use-audit-logs";

export function AuditLogView() {
  const [actionDraft, setActionDraft] = useState("");
  const [targetDraft, setTargetDraft] = useState("");
  const [filters, setFilters] = useState<AuditFilters>({ offset: 0 });
  const controller = useAuditLogs(filters);

  const apply = () => {
    setFilters({
      action: actionDraft.trim() === "" ? undefined : actionDraft.trim(),
      target: targetDraft.trim() === "" ? undefined : targetDraft.trim(),
      offset: 0,
    });
  };

  const reset = () => {
    setActionDraft("");
    setTargetDraft("");
    setFilters({ offset: 0 });
  };

  return (
    <div className="space-y-4">
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          apply();
        }}
      >
        <div className="space-y-1">
          <Label htmlFor="audit-action">Action</Label>
          <Input
            id="audit-action"
            value={actionDraft}
            onChange={(event) => setActionDraft(event.target.value)}
            placeholder="e.g. USER_UPDATED"
            className="w-56"
          />
        </div>
        <div className="space-y-1">
          <Label htmlFor="audit-target">Target</Label>
          <Input
            id="audit-target"
            value={targetDraft}
            onChange={(event) => setTargetDraft(event.target.value)}
            placeholder="e.g. user"
            className="w-56"
          />
        </div>
        <Button type="submit" size="sm">
          Apply filters
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={reset}>
          Reset
        </Button>
      </form>

      {controller.isLoading ? (
        <LoadingState label="Loading audit events…" />
      ) : controller.error !== null ? (
        <ErrorState description={controller.error}>
          <Button onClick={() => void controller.refresh()}>Retry</Button>
        </ErrorState>
      ) : controller.items.length === 0 ? (
        <EmptyState title="No audit events" description="No events match the current filters." />
      ) : (
        <Card>
          <AuditLogTable items={controller.items} />
        </Card>
      )}

      <Pagination
        total={controller.total}
        offset={controller.offset}
        limit={controller.limit}
        noun="event"
        onOffsetChange={(offset) => setFilters((current) => ({ ...current, offset }))}
      />
    </div>
  );
}
