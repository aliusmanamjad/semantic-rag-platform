export type QueryFilters = Record<string, string | number | boolean | undefined>;

// Root keys are invalidation prefixes. Keep them as the first element of the
// matching parametric key so one invalidateQueries call refreshes every filter
// variant and detail view for that resource.
export const queryKeys = {
  me: ["auth", "me"] as const,
  knowledgeBases: ["knowledge-bases"] as const,
  knowledgeBase: (kbId: string) => ["knowledge-bases", kbId] as const,
  documentsRoot: ["documents"] as const,
  documents: (filters: QueryFilters = {}) => ["documents", filters] as const,
  webCaptures: ["documents", "web-captures"] as const,
  ocrAttention: (filters: QueryFilters = {}) => ["documents", "attention", "ocr", filters] as const,
  failedJobAttention: (filters: QueryFilters = {}) =>
    ["documents", "attention", "failed-jobs", filters] as const,
  document: (documentId: string) => ["documents", documentId] as const,
  documentChunks: (documentId: string, filters: QueryFilters = {}) =>
    ["documents", documentId, "chunks", filters] as const,
  documentVersions: (documentId: string) => ["documents", documentId, "versions"] as const,
  documentJobs: (documentId: string) => ["documents", documentId, "jobs"] as const,
  duplicatesRoot: ["duplicates"] as const,
  duplicates: (filters: QueryFilters = {}) => ["duplicates", filters] as const,
  adminStats: ["admin", "stats"] as const,
  pipelineConfig: ["admin", "config"] as const,
  adminChatsRoot: ["admin", "chats"] as const,
  adminChats: (filters: QueryFilters = {}) => ["admin", "chats", filters] as const,
  adminChat: (conversationId: string) => ["admin", "chats", conversationId] as const,
  usersRoot: ["users"] as const,
  users: (filters: QueryFilters = {}) => ["users", filters] as const,
  userKbAccess: (userId: string) => ["users", userId, "kb-access"] as const,
  llmModels: ["llm-models"] as const,
  llmAssignments: ["llm-assignments"] as const,
  faqs: ["faqs"] as const,
  auditLogsRoot: ["audit-logs"] as const,
  auditLogs: (filters: QueryFilters = {}) => ["audit-logs", filters] as const,
  conversationsRoot: ["conversations"] as const,
  conversations: (filters: QueryFilters = {}) => ["conversations", filters] as const,
  conversation: (conversationId: string) => ["conversations", conversationId] as const,
  messages: (conversationId: string) => ["conversations", conversationId, "messages"] as const,
  apiClients: ["api-clients"] as const,
  health: ["health"] as const,
  readiness: ["ready"] as const,
};
