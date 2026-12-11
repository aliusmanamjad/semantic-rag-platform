import { apiFetch, apiPath, withQuery } from "./client";
import { queryKeys, type QueryFilters } from "./query-keys";
import {
  apiClientListSchema,
  auditLogPageSchema,
  conversationPageSchema,
  conversationSchema,
  healthSchema,
  messagePageSchema,
  readinessSchema,
  userPageSchema,
  userSchema,
} from "./schemas";
import type { Health, Readiness } from "./schemas";
import type {
  AdminStats,
  ApiClient,
  AuditLogPage,
  Conversation,
  ConversationPage,
  DocumentDetail,
  DocumentPage,
  DocumentVersion,
  DuplicatePage,
  KnowledgeBase,
  MessagePage,
  ProcessingJob,
  User,
  UserPage,
  WebCaptureSummary,
} from "./types";

export const apiQueries = {
  me: () => ({
    queryKey: queryKeys.me,
    queryFn: () => apiFetch<User>("/api/v1/auth/me", { schema: userSchema }),
  }),
  knowledgeBases: () => ({
    queryKey: queryKeys.knowledgeBases,
    queryFn: () => apiFetch<KnowledgeBase[]>("/api/v1/knowledge-bases"),
  }),
  knowledgeBase: (kbId: string) => ({
    queryKey: queryKeys.knowledgeBase(kbId),
    queryFn: () =>
      apiFetch<KnowledgeBase>(apiPath("/api/v1/knowledge-bases/{kb_id}", { kb_id: kbId })),
  }),
  documents: (filters: QueryFilters = {}) => ({
    queryKey: queryKeys.documents(filters),
    queryFn: () => apiFetch<DocumentPage>(withQuery("/api/v1/documents", filters)),
  }),
  webCaptures: () => ({
    queryKey: queryKeys.webCaptures,
    queryFn: () => apiFetch<WebCaptureSummary>("/api/v1/documents/web-captures"),
  }),
  document: (documentId: string) => ({
    queryKey: queryKeys.document(documentId),
    queryFn: () =>
      apiFetch<DocumentDetail>(apiPath("/api/v1/documents/{doc_id}", { doc_id: documentId })),
  }),
  documentVersions: (documentId: string) => ({
    queryKey: queryKeys.documentVersions(documentId),
    queryFn: () =>
      apiFetch<DocumentVersion[]>(
        apiPath("/api/v1/documents/{doc_id}/versions", { doc_id: documentId }),
      ),
  }),
  documentJobs: (documentId: string) => ({
    queryKey: queryKeys.documentJobs(documentId),
    queryFn: () =>
      apiFetch<ProcessingJob[]>(apiPath("/api/v1/documents/{doc_id}/jobs", { doc_id: documentId })),
  }),
  duplicates: (filters: QueryFilters = {}) => ({
    queryKey: queryKeys.duplicates(filters),
    queryFn: () => apiFetch<DuplicatePage>(withQuery("/api/v1/duplicates", filters)),
  }),
  adminStats: () => ({
    queryKey: queryKeys.adminStats,
    queryFn: () => apiFetch<AdminStats>("/api/v1/admin/stats"),
  }),
  users: (filters: QueryFilters = {}) => ({
    queryKey: queryKeys.users(filters),
    queryFn: () =>
      apiFetch<UserPage>(withQuery("/api/v1/users", filters), { schema: userPageSchema }),
  }),
  auditLogs: (filters: QueryFilters = {}) => ({
    queryKey: queryKeys.auditLogs(filters),
    queryFn: () =>
      apiFetch<AuditLogPage>(withQuery("/api/v1/audit-logs", filters), {
        schema: auditLogPageSchema,
      }),
  }),
  conversations: (filters: QueryFilters = {}) => ({
    queryKey: queryKeys.conversations(filters),
    queryFn: () =>
      apiFetch<ConversationPage>(withQuery("/api/v1/conversations", filters), {
        schema: conversationPageSchema,
      }),
  }),
  conversation: (conversationId: string) => ({
    queryKey: queryKeys.conversation(conversationId),
    queryFn: () =>
      apiFetch<Conversation>(
        apiPath("/api/v1/conversations/{conversation_id}", { conversation_id: conversationId }),
        { schema: conversationSchema },
      ),
  }),
  messages: (conversationId: string) => ({
    queryKey: queryKeys.messages(conversationId),
    queryFn: () =>
      apiFetch<MessagePage>(
        apiPath("/api/v1/conversations/{conversation_id}/messages", {
          conversation_id: conversationId,
        }),
        { schema: messagePageSchema },
      ),
  }),
  apiClients: () => ({
    queryKey: queryKeys.apiClients,
    queryFn: () => apiFetch<ApiClient[]>("/api/v1/api-clients", { schema: apiClientListSchema }),
  }),
  health: () => ({
    queryKey: queryKeys.health,
    queryFn: () => apiFetch<Health>("/health", { schema: healthSchema }),
  }),
  readiness: () => ({
    queryKey: queryKeys.readiness,
    queryFn: () => apiFetch<Readiness>("/ready", { schema: readinessSchema }),
  }),
};
