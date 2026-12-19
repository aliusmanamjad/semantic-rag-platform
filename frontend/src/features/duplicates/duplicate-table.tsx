import Link from "next/link";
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

function DocumentCell({
  title,
  url,
  documentId,
  fallbackId,
  basePath,
}: {
  title: string | undefined;
  url: string | null | undefined;
  documentId: string | null | undefined;
  fallbackId: string;
  basePath: string;
}) {
  const label = title ?? fallbackId;
  return (
    <div className="max-w-56 space-y-1">
      {documentId !== null && documentId !== undefined ? (
        <Link href={`${basePath}/documents/${documentId}`} className="font-medium hover:underline">
          {label}
        </Link>
      ) : (
        <span className="font-medium">{label}</span>
      )}
      {url !== null && url !== undefined && (
        <p className="truncate text-xs text-muted-foreground">{url}</p>
      )}
    </div>
  );
}

interface Props {
  items: DuplicateCandidate[];
  basePath?: string;
  onDecide: (candidate: DuplicateCandidate) => void;
  onHistory: (candidate: DuplicateCandidate) => void;
}

export function DuplicateTable({ items, basePath = "/admin", onDecide, onHistory }: Props) {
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
            <TableCell>
              <DocumentCell
                title={item.source_title}
                url={item.source_url}
                documentId={item.source_document_id}
                fallbackId={item.source_version_id}
                basePath={basePath}
              />
            </TableCell>
            <TableCell>
              <DocumentCell
                title={item.matched_title}
                url={item.matched_url}
                documentId={item.matched_document_id}
                fallbackId={item.matched_version_id}
                basePath={basePath}
              />
            </TableCell>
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
