export type QueryFilters = Record<string, string | number | boolean | undefined>;

export const queryKeys = {
  me: ["auth", "me"] as const,
  knowledgeBases: ["knowledge-bases"] as const,
  knowledgeBase: (kbId: string) => ["knowledge-bases", kbId] as const,
  documents: (filters: QueryFilters = {}) => ["documents", filters] as const,
  document: (documentId: string) => ["documents", documentId] as const,
  documentVersions: (documentId: string) => ["documents", documentId, "versions"] as const,
  documentJobs: (documentId: string) => ["documents", documentId, "jobs"] as const,
  duplicates: (filters: QueryFilters = {}) => ["duplicates", filters] as const,
  adminStats: ["admin", "stats"] as const,
  users: (filters: QueryFilters = {}) => ["users", filters] as const,
  auditLogs: (filters: QueryFilters = {}) => ["audit-logs", filters] as const,
  conversations: (filters: QueryFilters = {}) => ["conversations", filters] as const,
  conversation: (conversationId: string) => ["conversations", conversationId] as const,
  messages: (conversationId: string) => ["conversations", conversationId, "messages"] as const,
  apiClients: ["api-clients"] as const,
  health: ["health"] as const,
  readiness: ["ready"] as const,
};
