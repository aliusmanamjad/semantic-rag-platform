"use client";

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
import type { KnowledgeBase } from "@/lib/api/types";
import { AccessBadge } from "./access-badge";

interface Props {
  items: KnowledgeBase[];
  onEdit: (item: KnowledgeBase) => void;
  onDelete: (item: KnowledgeBase) => void;
}

export function KnowledgeBaseTable({ items, onEdit, onDelete }: Props) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Access</TableHead>
          <TableHead>Documents</TableHead>
          <TableHead>Created</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => (
          <TableRow key={item.id}>
            <TableCell>
              <Link
                className="font-medium text-primary hover:underline"
                href={`/admin/documents?kb_id=${encodeURIComponent(item.id)}`}
              >
                {item.name}
              </Link>
              {item.description !== undefined && item.description !== null && (
                <span className="block text-xs text-muted-foreground">{item.description}</span>
              )}
            </TableCell>
            <TableCell>
              <AccessBadge level={item.access_level} />
            </TableCell>
            <TableCell className="tabular-nums">
              <Link
                aria-label={`View documents in ${item.name}`}
                className="text-primary hover:underline"
                href={`/admin/documents?kb_id=${encodeURIComponent(item.id)}`}
              >
                {item.document_count}
              </Link>
            </TableCell>
            <TableCell className="text-muted-foreground">
              {new Date(item.created_at).toLocaleDateString()}
            </TableCell>
            <TableCell className="space-x-2 text-right">
              <Button type="button" size="sm" variant="outline" onClick={() => onEdit(item)}>
                Edit
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => onDelete(item)}>
                Delete
              </Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
