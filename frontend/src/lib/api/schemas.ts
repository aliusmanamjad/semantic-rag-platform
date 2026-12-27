import { z } from "zod";

export const errorResponseSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    request_id: z.string(),
  }),
});
export type ErrorResponse = z.infer<typeof errorResponseSchema>;

export const healthSchema = z.object({ status: z.literal("ok") });
export type Health = z.infer<typeof healthSchema>;

export const readinessSchema = z.object({
  status: z.literal("ready"),
  checks: z.record(z.string(), z.unknown()),
});
export type Readiness = z.infer<typeof readinessSchema>;

export const publicSessionSchema = z.object({ expires_at: z.string() });
export type PublicSessionPayload = z.infer<typeof publicSessionSchema>;

export const userSchema = z.object({
  id: z.string(),
  email: z.string(),
  role: z.enum(["admin", "reviewer", "user"]),
  is_active: z.boolean(),
  created_at: z.string(),
});

export const sourceSchema = z.object({
  document_name: z.string(),
  page: z.number().int().min(1),
  chunk_id: z.string(),
  score: z.number(),
});

export const ragAnswerSchema = z.object({
  answer: z.string(),
  sources: z.array(sourceSchema),
  evidence_level: z.enum(["GROUNDED", "UNCERTAIN", "NO_EVIDENCE"]),
  confidence: z.enum(["HIGH", "MEDIUM", "LOW"]),
  retrieval_meta: z
    .object({ top_k: z.number().optional(), mock: z.boolean().optional() })
    .passthrough()
    .optional(),
});

export const conversationSchema = z.object({
  id: z.string(),
  title: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
  message_count: z.number().int().min(0),
});

export const conversationPageSchema = z.object({
  items: z.array(conversationSchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(0),
  offset: z.number().int().min(0),
});

export const messageSchema = z.object({
  id: z.string(),
  role: z.enum(["user", "assistant"]),
  content: z.string(),
  sources: z.array(sourceSchema),
  status: z.enum(["complete", "incomplete"]),
  created_at: z.string(),
});

export const messagePageSchema = z.object({
  items: z.array(messageSchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(0),
  offset: z.number().int().min(0),
});

export const ragStreamEventSchema = z.discriminatedUnion("type", [
  z.object({ type: z.literal("token"), delta: z.string() }),
  z.object({ type: z.literal("sources"), sources: z.array(sourceSchema) }),
  z.object({ type: z.literal("done"), answer: ragAnswerSchema }),
  z.object({ type: z.literal("error"), code: z.string(), message: z.string() }),
]);

export const userPageSchema = z.object({
  items: z.array(userSchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(0),
  offset: z.number().int().min(0),
});

export const auditLogSchema = z.object({
  id: z.string(),
  actor_user_id: z.string().nullable().optional(),
  action: z.string(),
  target: z.string(),
  created_at: z.string(),
});

export const auditLogPageSchema = z.object({
  items: z.array(auditLogSchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(0),
  offset: z.number().int().min(0),
});

export const apiClientSchema = z.object({
  id: z.string(),
  name: z.string(),
  kb_ids: z.array(z.string()),
  created_at: z.string(),
  revoked_at: z.string().nullable().optional(),
});

export const apiClientWithKeySchema = apiClientSchema.extend({ key: z.string() });

export const apiClientListSchema = z.array(apiClientSchema);
