"use client";

import { ExternalLink } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { Document, KnowledgeBase } from "@/lib/api/types";
import { DocumentStatusBadge } from "./status-badge";

interface Props {
  items: Document[];
  knowledgeBases: KnowledgeBase[];
  onRetry: (id: string) => void;
  onReprocess: (id: string) => void;
  onArchive: (id: string) => void;
  onRestore: (id: string) => void;
  basePath?: string;
  canManageArchive?: boolean;
}

export function DocumentTable({
  items,
  knowledgeBases,
  onRetry,
  onReprocess,
  onArchive,
  onRestore,
  basePath = "/admin",
  canManageArchive = true,
}: Props) {
  const names = new Map(knowledgeBases.map((item) => [item.id, item.name]));
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Document</TableHead>
          <TableHead>Knowledge base</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Updated</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => (
          <TableRow key={item.id}>
            <TableCell>
              <span className="font-medium">{item.title}</span>
              <span className="block text-xs text-muted-foreground">{item.filename}</span>
              {item.source_url !== undefined && item.source_url !== null && (
                <a
                  href={item.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
                >
                  Website source
                  <ExternalLink className="size-3" aria-hidden="true" />
                </a>
              )}
              {item.archived_at !== undefined && item.archived_at !== null && (
                <span className="block text-xs text-muted-foreground">
                  Archived {new Date(item.archived_at).toLocaleDateString()}
                </span>
              )}
              {item.error_message !== undefined && item.error_message !== null && (
                <span className="block text-xs text-destructive" role="alert">
                  {item.error_message}
                </span>
              )}
            </TableCell>
            <TableCell>{names.get(item.kb_id) ?? item.kb_id}</TableCell>
            <TableCell>
              <DocumentStatusBadge status={item.status} />
            </TableCell>
            <TableCell className="text-muted-foreground">
              {new Date(item.updated_at).toLocaleString()}
            </TableCell>
            <TableCell className="space-x-2 text-right">
              <Button asChild size="sm" variant="outline">
                <Link href={`${basePath}/documents/${encodeURIComponent(item.id)}`}>View</Link>
              </Button>
              {item.archived_at === undefined || item.archived_at === null ? (
                <>
                  {item.status === "FAILED" ? (
                    <Button size="sm" variant="secondary" onClick={() => onRetry(item.id)}>
                      Retry
                    </Button>
                  ) : null}
                  {(item.status === "INDEXED" || item.status === "REJECTED") && (
                    <Button size="sm" variant="ghost" onClick={() => onReprocess(item.id)}>
                      Reprocess
                    </Button>
                  )}
                  {canManageArchive && (
                    <Button size="sm" variant="outline" onClick={() => onArchive(item.id)}>
                      Archive
                    </Button>
                  )}
                </>
              ) : canManageArchive ? (
                <Button size="sm" variant="secondary" onClick={() => onRestore(item.id)}>
                  Restore
                </Button>
              ) : null}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
