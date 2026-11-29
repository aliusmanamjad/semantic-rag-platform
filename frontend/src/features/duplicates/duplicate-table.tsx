import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { DuplicateCandidate } from "@/lib/api/types";
import { DuplicateStatusBadge } from "./status-badge";

const levelLabels: Record<DuplicateCandidate["level"], string> = {
  L1_EXACT: "Exact",
  L2_CONTENT: "Content",
  L3_NEAR: "Near",
};

interface Props {
  items: DuplicateCandidate[];
  onDecide: (candidate: DuplicateCandidate) => void;
  onHistory: (candidate: DuplicateCandidate) => void;
}

export function DuplicateTable({ items, onDecide, onHistory }: Props) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Source</TableHead>
          <TableHead>Match</TableHead>
          <TableHead>Level</TableHead>
          <TableHead>Score</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => (
          <TableRow key={item.id}>
            <TableCell className="font-medium">
              {item.source_title ?? item.source_version_id}
            </TableCell>
            <TableCell>{item.matched_title ?? item.matched_version_id}</TableCell>
            <TableCell>
              <Badge variant="outline">{levelLabels[item.level]}</Badge>
            </TableCell>
            <TableCell className="tabular-nums">{Math.round(item.score * 100)}%</TableCell>
            <TableCell>
              <DuplicateStatusBadge status={item.status} />
            </TableCell>
            <TableCell className="space-x-2 text-right">
              {item.status === "PENDING" && (
                <Button type="button" size="sm" onClick={() => onDecide(item)}>
                  Decide
                </Button>
              )}
              <Button type="button" size="sm" variant="outline" onClick={() => onHistory(item)}>
                History
              </Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
