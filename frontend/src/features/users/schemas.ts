import { z } from "zod";
import type { UserPatch } from "@/lib/api/types";

export const userAccessSchema = z.object({
  role: z.enum(["admin", "reviewer", "user"]),
  status: z.enum(["active", "inactive"]),
  kb_ids: z.array(z.string()),
});

export type UserAccessFormValues = z.infer<typeof userAccessSchema>;

export function toUserPatch(values: UserAccessFormValues): UserPatch {
  return { role: values.role, is_active: values.status === "active" };
}
