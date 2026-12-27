import { apiFetch, apiPath, withQuery } from "./client";
import type { ApiRequestPath } from "./client";
import {
  apiClientWithKeySchema,
  conversationSchema,
  publicSessionSchema,
  ragStreamEventSchema,
  userSchema,
} from "./schemas";
import { streamSse } from "./stream";
import type {
  ApiClientWithKey,
  ApiClientWrite,
  Conversation,
  ConversationWrite,
  Document,
  DuplicateCandidate,
  DuplicateDecision,
  Feedback,
  FeedbackWrite,
  KnowledgeBase,
  KnowledgeBaseWrite,
  LlmAssignment,
  LlmAssignmentWrite,
  LlmModel,
  LlmModelPatch,
  LlmModelWrite,
  PublicSession,
  RagQuery,
  RagStreamEvent,
  User,
  UserKbAccess,
  UserKbAccessWrite,
  UserPatch,
  WebIngestResult,
  UatFeedbackWrite,
  UatIdentity,
  UatIdentityWrite,
  UatTurn,
} from "./types";

export function createConversation(title?: string): Promise<Conversation> {
  const body: ConversationWrite = title === undefined ? {} : { title };
  return apiFetch("/api/v1/conversations", {
    method: "POST",
    body,
    schema: conversationSchema,
  });
}

export function updateConversation(id: string, title: string): Promise<Conversation> {
  const body: ConversationWrite = { title };
  return apiFetch(apiPath("/api/v1/conversations/{conversation_id}", { conversation_id: id }), {
    method: "PATCH",
    body,
    schema: conversationSchema,
  });
}

export function deleteConversation(id: string): Promise<void> {
  return apiFetch<void>(
    apiPath("/api/v1/conversations/{conversation_id}", { conversation_id: id }),
    {
      method: "DELETE",
    },
  );
}

export function createPublicSession(): Promise<PublicSession> {
  return apiFetch("/api/v1/public/sessions", {
    method: "POST",
    schema: publicSessionSchema,
  });
}

function streamChat(
  path: "/api/v1/rag/chat" | "/api/v1/public/chat",
  query: RagQuery,
  onEvent: (event: RagStreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  return streamSse<RagStreamEvent>(path, {
    body: query,
    onEvent,
    signal,
    schema: ragStreamEventSchema,
    isTerminal: (event) => event.type === "done" || event.type === "error",
  });
}

export function ragChat(
  query: RagQuery,
  onEvent: (event: RagStreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  return streamChat("/api/v1/rag/chat", query, onEvent, signal);
}

export function publicChat(
  query: RagQuery,
  onEvent: (event: RagStreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  return streamChat("/api/v1/public/chat", query, onEvent, signal);
}

export function createKnowledgeBase(body: KnowledgeBaseWrite): Promise<KnowledgeBase> {
  return apiFetch("/api/v1/knowledge-bases", { method: "POST", body });
}

export function updateKnowledgeBase(id: string, body: KnowledgeBaseWrite): Promise<KnowledgeBase> {
  return apiFetch(apiPath("/api/v1/knowledge-bases/{kb_id}", { kb_id: id }), {
    method: "PATCH",
    body,
  });
}

export function deleteKnowledgeBase(id: string): Promise<void> {
  return apiFetch<void>(apiPath("/api/v1/knowledge-bases/{kb_id}", { kb_id: id }), {
    method: "DELETE",
  });
}

export function uploadDocument(file: File, kbId: string): Promise<Document> {
  const body = new FormData();
  body.set("file", file);
  body.set("kb_id", kbId);
  return apiFetch("/api/v1/documents", { method: "POST", body });
}

export function scanInbox(kbId?: string): Promise<{ enqueued: number; rejected: number }> {
  const path = withQuery("/api/v1/documents/inbox-scan", kbId === undefined ? {} : { kb_id: kbId });
  return apiFetch(path, { method: "POST" });
}

export function setUserKbAccess(userId: string, kbIds: string[]): Promise<UserKbAccess> {
  return apiFetch(apiPath("/api/v1/users/{user_id}/kb-access", { user_id: userId }), {
    method: "PUT",
    body: { kb_ids: kbIds } satisfies UserKbAccessWrite,
  });
}

export function createLlmModel(body: LlmModelWrite): Promise<LlmModel> {
  return apiFetch("/api/v1/llm-models", { method: "POST", body });
}

export function updateLlmModel(id: string, body: LlmModelPatch): Promise<LlmModel> {
  return apiFetch(apiPath("/api/v1/llm-models/{model_id}", { model_id: id }), {
    method: "PATCH",
    body,
  });
}

export function deleteLlmModel(id: string): Promise<void> {
  return apiFetch<void>(apiPath("/api/v1/llm-models/{model_id}", { model_id: id }), {
    method: "DELETE",
  });
}

export function assignLlm(body: LlmAssignmentWrite): Promise<LlmAssignment> {
  return apiFetch("/api/v1/llm-assignments", { method: "PUT", body });
}

export function unassignLlm(id: string): Promise<void> {
  return apiFetch<void>(apiPath("/api/v1/llm-assignments/{assignment_id}", { assignment_id: id }), {
    method: "DELETE",
  });
}

export function setLlmAssignmentActive(id: string, isActive: boolean): Promise<LlmAssignment> {
  return apiFetch(apiPath("/api/v1/llm-assignments/{assignment_id}", { assignment_id: id }), {
    method: "PATCH",
    body: { is_active: isActive },
  });
}

export function recordFeedback(body: FeedbackWrite): Promise<Feedback> {
  return apiFetch("/api/v1/feedback", { method: "POST", body });
}

export function recordPublicFeedback(body: FeedbackWrite): Promise<Feedback> {
  return apiFetch("/api/v1/public/feedback", { method: "POST", body });
}

export function getUatIdentity(): Promise<UatIdentity | null> {
  return apiFetch("/api/v1/public/uat/identity" as ApiRequestPath);
}

export function registerUatIdentity(body: UatIdentityWrite): Promise<UatIdentity> {
  return apiFetch("/api/v1/public/uat/identity" as ApiRequestPath, { method: "POST", body });
}

export function recordUatFeedback(body: UatFeedbackWrite): Promise<UatTurn> {
  return apiFetch("/api/v1/public/uat/feedback" as ApiRequestPath, { method: "POST", body });
}

export function ingestWebCaptures(kbId: string): Promise<WebIngestResult> {
  return apiFetch("/api/v1/documents/web-ingest", {
    method: "POST",
    body: { kb_id: kbId },
  });
}

function documentAction(
  path: "/api/v1/documents/{doc_id}/reprocess" | "/api/v1/documents/{doc_id}/retry",
  id: string,
): Promise<Document> {
  return apiFetch(apiPath(path, { doc_id: id }), { method: "POST" });
}

export function reprocessDocument(id: string): Promise<Document> {
  return documentAction("/api/v1/documents/{doc_id}/reprocess", id);
}

export function retryDocument(id: string): Promise<Document> {
  return documentAction("/api/v1/documents/{doc_id}/retry", id);
}

export function archiveDocument(id: string): Promise<Document> {
  return apiFetch(apiPath("/api/v1/documents/{doc_id}", { doc_id: id }), { method: "DELETE" });
}

export function restoreDocument(id: string): Promise<Document> {
  return apiFetch(apiPath("/api/v1/documents/{doc_id}/restore", { doc_id: id }), {
    method: "POST",
  });
}

export function decideDuplicate(id: string, body: DuplicateDecision): Promise<DuplicateCandidate> {
  return apiFetch(apiPath("/api/v1/duplicates/{candidate_id}/decision", { candidate_id: id }), {
    method: "POST",
    body,
  });
}

export function updateUser(id: string, body: UserPatch): Promise<User> {
  return apiFetch(apiPath("/api/v1/users/{user_id}", { user_id: id }), {
    method: "PATCH",
    body,
    schema: userSchema,
  });
}

export function createApiClient(body: ApiClientWrite): Promise<ApiClientWithKey> {
  return apiFetch("/api/v1/api-clients", {
    method: "POST",
    body,
    schema: apiClientWithKeySchema,
  });
}

export function revokeApiClient(id: string): Promise<void> {
  return apiFetch<void>(apiPath("/api/v1/api-clients/{client_id}", { client_id: id }), {
    method: "DELETE",
  });
}
