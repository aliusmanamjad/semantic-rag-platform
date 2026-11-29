"use client";

import { useQuery } from "@tanstack/react-query";
import { LoadingState } from "@/components/layout/states";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ApiError } from "@/lib/api/client";
import { apiQueries } from "@/lib/api/queries";
import type { DuplicateCandidate } from "@/lib/api/types";
import { adminErrorMessage } from "@/features/admin/errors";
import { DuplicateStatusBadge } from "./status-badge";

interface Props {
  candidate: DuplicateCandidate | null;
  onOpenChange: (open: boolean) => void;
}

export function DecisionHistoryDialog({ candidate, onOpenChange }: Props) {
  const enabled = candidate !== null;
  const target = candidate?.id ?? "";
  const history = useQuery({
    ...apiQueries.auditLogs({ target, limit: 20 }),
    enabled,
  });

  return (
    <Dialog open={enabled} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Decision history</DialogTitle>
          <DialogDescription>
            Current status is authoritative. Audit records show decision events only; the contract
            does not expose per-decision notes or outcomes.
          </DialogDescription>
        </DialogHeader>
        {candidate !== null && (
          <div className="mb-3 flex items-center gap-2">
            <span className="text-sm text-muted-foreground">Current status</span>
            <DuplicateStatusBadge status={candidate.status} />
          </div>
        )}
        {history.isPending ? (
          <LoadingState label="Loading audit records…" />
        ) : history.error !== null ? (
          <p
            role="alert"
            className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
          >
            {adminErrorMessage(history.error, "load decision history")}
            {history.error instanceof ApiError ? ` (${history.error.requestId})` : ""}
          </p>
        ) : history.data?.items.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No audit records returned for this candidate.
          </p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Action</TableHead>
                <TableHead>Actor</TableHead>
                <TableHead>When</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {history.data?.items.map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell className="font-medium">{entry.action}</TableCell>
                  <TableCell className="max-w-40 truncate font-mono text-xs">
                    {entry.actor_user_id}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {new Date(entry.created_at).toLocaleString()}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </DialogContent>
    </Dialog>
  );
}
