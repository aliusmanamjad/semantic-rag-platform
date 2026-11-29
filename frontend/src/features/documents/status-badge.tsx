import { Badge } from "@/components/ui/badge";
import { documentStatusLabel, documentStatusVariant, type DocumentStatus } from "./status";

export function DocumentStatusBadge({ status }: { status: DocumentStatus }) {
  return <Badge variant={documentStatusVariant(status)}>{documentStatusLabel(status)}</Badge>;
}
