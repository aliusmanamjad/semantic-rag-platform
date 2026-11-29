import { Badge, type BadgeProps } from "@/components/ui/badge";
import type { DuplicateStatus } from "./use-duplicates";

type Variant = NonNullable<BadgeProps["variant"]>;

const variants: Record<DuplicateStatus, Variant> = {
  PENDING: "warning",
  APPROVED: "success",
  REJECTED: "destructive",
};

export function DuplicateStatusBadge({ status }: { status: DuplicateStatus }) {
  return <Badge variant={variants[status]}>{status}</Badge>;
}
