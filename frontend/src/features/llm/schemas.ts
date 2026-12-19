import { z } from "zod";

export const llmModelSchema = z
  .object({
    label: z.string().min(1, "A label is required."),
    kind: z.enum(["local", "cloud"]),
    model: z.string().min(1, "A model name is required."),
    base_url: z.string().optional(),
    api_key: z.string().optional(),
  })
  .refine((values) => values.kind !== "cloud" || (values.base_url ?? "").trim().length > 0, {
    message: "A cloud endpoint needs a base URL.",
    path: ["base_url"],
  });

export type LlmModelFormValues = z.infer<typeof llmModelSchema>;

export const llmRoles = [
  { value: "admin", label: "Admin" },
  { value: "reviewer", label: "Reviewer" },
  { value: "user", label: "User" },
  { value: "public", label: "Public chatbot" },
  { value: "api", label: "API client" },
] as const;
