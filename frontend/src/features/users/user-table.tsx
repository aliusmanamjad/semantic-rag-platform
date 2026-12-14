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
import type { User } from "@/lib/api/types";

interface Props {
  items: User[];
  currentUserId?: string;
  onEdit: (item: User) => void;
}

export function UserTable({ items, currentUserId, onEdit }: Props) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>User</TableHead>
          <TableHead>Role</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Created</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => {
          const isSelf = item.id === currentUserId;
          return (
            <TableRow key={item.id}>
              <TableCell>
                <span className="font-medium">{item.email}</span>
                {isSelf && (
                  <Badge variant="outline" className="ml-2">
                    You
                  </Badge>
                )}
              </TableCell>
              <TableCell>
                <Badge variant={item.role === "admin" ? "default" : "secondary"}>
                  {item.role === "admin" ? "Admin" : item.role === "reviewer" ? "Reviewer" : "User"}
                </Badge>
              </TableCell>
              <TableCell>
                <Badge variant={item.is_active ? "success" : "destructive"}>
                  {item.is_active ? "Active" : "Inactive"}
                </Badge>
              </TableCell>
              <TableCell className="text-muted-foreground">
                {new Date(item.created_at).toLocaleDateString()}
              </TableCell>
              <TableCell className="text-right">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={isSelf}
                  onClick={() => onEdit(item)}
                >
                  Edit access
                </Button>
              </TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}
