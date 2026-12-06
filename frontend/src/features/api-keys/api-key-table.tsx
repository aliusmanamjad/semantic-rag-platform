"use client";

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
import type { ApiClient } from "@/lib/api/types";

interface Props {
  items: ApiClient[];
  kbNames: Map<string, string>;
  mutating: boolean;
  onRevoke: (client: ApiClient) => void;
}

export function ApiKeyTable({ items, kbNames, mutating, onRevoke }: Props) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Knowledge bases</TableHead>
          <TableHead>Created</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((client) => {
          const revoked = client.revoked_at !== undefined && client.revoked_at !== null;
          return (
            <TableRow key={client.id}>
              <TableCell className="font-medium">{client.name}</TableCell>
              <TableCell className="text-muted-foreground">
                {client.kb_ids.map((id) => kbNames.get(id) ?? id).join(", ") || "—"}
              </TableCell>
              <TableCell className="whitespace-nowrap text-muted-foreground">
                {new Date(client.created_at).toLocaleDateString()}
              </TableCell>
              <TableCell>
                <Badge variant={revoked ? "destructive" : "success"}>
                  {revoked ? "Revoked" : "Active"}
                </Badge>
              </TableCell>
              <TableCell className="text-right">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={revoked || mutating}
                  onClick={() => onRevoke(client)}
                >
                  Revoke
                </Button>
              </TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}
