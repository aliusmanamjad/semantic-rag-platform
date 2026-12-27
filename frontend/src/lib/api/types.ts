import type { components, operations } from "./generated";

export type ApiSchemas = components["schemas"];

export type User = ApiSchemas["User"];
export type UserPatch = ApiSchemas["UserPatch"];
export type UserKbAccess = ApiSchemas["UserKbAccess"];
export type UserKbAccessWrite = ApiSchemas["UserKbAccessWrite"];
export type LlmModel = ApiSchemas["LlmModel"];
export type LlmModelWrite = ApiSchemas["LlmModelWrite"];
export type LlmModelPatch = ApiSchemas["LlmModelPatch"];
export type LlmAssignment = ApiSchemas["LlmAssignment"];
export type LlmAssignmentWrite = ApiSchemas["LlmAssignmentWrite"];
export type Faq = ApiSchemas["Faq"];
export type Feedback = ApiSchemas["Feedback"];
export type FeedbackWrite = ApiSchemas["FeedbackWrite"];
export type FeedbackPage = ApiSchemas["FeedbackPage"];

// Temporary UAT presentation types (kept explicit until OpenAPI is regenerated after approval).
export interface UatIdentity {
  name: string;
  contact: string;
  registered_at: string;
}
export interface UatIdentityWrite {
  name: string;
  contact: string;
}
export interface UatFeedbackWrite {
  message_ref: string;
  verdict: "approved" | "disapproved";
  comment?: string | null;
}
export interface UatTurn {
  id: string;
  message_ref: string;
  question: string;
  answer: string;
  verdict: "approved" | "disapproved" | null;
  comment: string | null;
  confidence: string | null;
  evidence_level: string | null;
  sources: Source[] | null;
  execution_trace: Record<string, unknown> | null;
  created_at: string;
  feedback_at: string | null;
}
export interface UatParticipant {
  name: string;
  contact: string;
  question_count: number;
  feedback_count: number;
  approved_count: number;
  disapproved_count: number;
  turns: UatTurn[];
}
export interface UatParticipantsPage {
  items: UatParticipant[];
  total: number;
  limit: number;
  offset: number;
}
export type KnowledgeBase = ApiSchemas["KnowledgeBase"];
export type KnowledgeBaseWrite = ApiSchemas["KnowledgeBaseWrite"];
export type Document = ApiSchemas["Document"];
export type DocumentPage = ApiSchemas["DocumentPage"];
export type Chunk = ApiSchemas["Chunk"];
export type ChunkPage = ApiSchemas["ChunkPage"];
export type DocumentVersion = ApiSchemas["DocumentVersion"];
export type ProcessingJob = ApiSchemas["ProcessingJob"];
export type PageExtraction = ApiSchemas["PageExtraction"];
export type DocumentDetail = ApiSchemas["DocumentDetail"];
export type DuplicateCandidate = ApiSchemas["DuplicateCandidate"];
export type DuplicateDecision = ApiSchemas["DuplicateDecision"];
export type DuplicatePage = ApiSchemas["DuplicatePage"];
export type AdminStats = ApiSchemas["AdminStats"];
export type UserPage = ApiSchemas["UserPage"];
export type AuditLog = ApiSchemas["AuditLog"];
export type AuditLogPage = ApiSchemas["AuditLogPage"];
export type Conversation = ApiSchemas["Conversation"];
export type ConversationWrite = ApiSchemas["ConversationWrite"];
export type ConversationPage = ApiSchemas["ConversationPage"];
export type Message = ApiSchemas["Message"];
export type MessagePage = ApiSchemas["MessagePage"];
export type Source = ApiSchemas["Source"];
export type RagQuery = ApiSchemas["RagQuery"];
export type RagAnswer = ApiSchemas["RagAnswer"];
export type PublicSession = ApiSchemas["PublicSession"];
export type RagStreamEvent = ApiSchemas["RagStreamEvent"];
export type TokenEvent = ApiSchemas["TokenEvent"];
export type SourcesEvent = ApiSchemas["SourcesEvent"];
export type DoneEvent = ApiSchemas["DoneEvent"];
export type StreamErrorEvent = ApiSchemas["StreamErrorEvent"];
export type ApiClient = ApiSchemas["ApiClient"];
export type ApiClientWithKey = ApiSchemas["ApiClientWithKey"];
export type ApiClientWrite = ApiSchemas["ApiClientWrite"];
export type WebCaptureDocument = ApiSchemas["WebCaptureDocument"];
export type WebCaptureSummary = ApiSchemas["WebCaptureSummary"];
export type WebIngestResult = ApiSchemas["WebIngestResult"];
export type OcrAttentionItem = ApiSchemas["OcrAttentionItem"];
export type OcrAttentionPage = ApiSchemas["OcrAttentionPage"];
export type FailedJobItem = ApiSchemas["FailedJobItem"];
export type FailedJobPage = ApiSchemas["FailedJobPage"];
export type DocumentProvenance = ApiSchemas["DocumentProvenance"];
export type ChatSummary = ApiSchemas["ChatSummary"];
export type ChatPage = ApiSchemas["ChatPage"];
export type ChatMessageRead = ApiSchemas["ChatMessageRead"];
export type ChatDetail = ApiSchemas["ChatDetail"];
export type ConfigSummary = ApiSchemas["ConfigSummary"];

export type OperationId = keyof operations;
