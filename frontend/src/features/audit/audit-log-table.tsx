"use client";

import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { AuditLog } from "@/lib/api/types";

interface Props {
  items: AuditLog[];
}

export function AuditLogTable({ items }: Props) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>When</TableHead>
          <TableHead>Action</TableHead>
          <TableHead>Target</TableHead>
          <TableHead>Actor</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => (
          <TableRow key={item.id}>
            <TableCell className="whitespace-nowrap text-muted-foreground">
              {new Date(item.created_at).toLocaleString()}
            </TableCell>
            <TableCell>
              <Badge variant="secondary">{item.action}</Badge>
            </TableCell>
            <TableCell className="font-mono text-xs">{item.target}</TableCell>
            <TableCell className="font-mono text-xs text-muted-foreground">
              {item.actor_user_id === undefined || item.actor_user_id === null
                ? "system"
                : `${item.actor_user_id.slice(0, 8)}…`}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
