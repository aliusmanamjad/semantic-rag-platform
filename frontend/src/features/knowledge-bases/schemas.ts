import { z } from "zod";

export const knowledgeBaseSchema = z.object({
  name: z.string().trim().min(1, "Enter a name").max(120, "Name is too long"),
  description: z.string().trim().max(500, "Description is too long").optional(),
  access_level: z.enum(["private", "authenticated", "public"]),
});

export type KnowledgeBaseFormValues = z.infer<typeof knowledgeBaseSchema>;
