import { Badge } from "@/components/ui/badge";
import type { KnowledgeBase } from "@/lib/api/types";

const variants = {
  private: "secondary",
  authenticated: "default",
  public: "success",
} as const;

export function AccessBadge({ level }: { level: KnowledgeBase["access_level"] }) {
  return <Badge variant={variants[level]}>{level}</Badge>;
}
