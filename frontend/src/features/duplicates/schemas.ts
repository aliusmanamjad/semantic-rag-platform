import { z } from "zod";

export const duplicateDecisionSchema = z.object({
  outcome: z.enum(["APPROVED", "REJECTED"]),
  note: z.string().trim().max(500, "Note is too long").optional(),
});

export type DuplicateDecisionFormValues = z.infer<typeof duplicateDecisionSchema>;
