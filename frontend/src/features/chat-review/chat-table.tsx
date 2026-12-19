import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ChatSummary } from "@/lib/api/types";

export function ChatTable({
  items,
  onReview,
  selectedId,
}: {
  items: ChatSummary[];
  onReview: (conversationId: string) => void;
  selectedId?: string | null;
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Conversation</TableHead>
          <TableHead>Owner</TableHead>
          <TableHead>Messages</TableHead>
          <TableHead>Last activity</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => (
          <TableRow key={item.id}>
            <TableCell className="max-w-64">
              <p className="truncate font-medium">{item.title}</p>
            </TableCell>
            <TableCell className="max-w-48 truncate">
              {item.owner_email ?? "Public session"}
            </TableCell>
            <TableCell className="tabular-nums">{item.message_count}</TableCell>
            <TableCell className="whitespace-nowrap text-muted-foreground">
              {item.last_message_at === null || item.last_message_at === undefined
                ? "No messages"
                : new Date(item.last_message_at).toLocaleString()}
            </TableCell>
            <TableCell className="text-right">
              <Button
                type="button"
                size="sm"
                variant={selectedId === item.id ? "secondary" : "outline"}
                onClick={() => onReview(item.id)}
              >
                Review
              </Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
