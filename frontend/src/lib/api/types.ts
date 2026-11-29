import type { components, operations } from "./generated";

export type ApiSchemas = components["schemas"];

export type User = ApiSchemas["User"];
export type KnowledgeBase = ApiSchemas["KnowledgeBase"];
export type KnowledgeBaseWrite = ApiSchemas["KnowledgeBaseWrite"];
export type Document = ApiSchemas["Document"];
export type DocumentPage = ApiSchemas["DocumentPage"];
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

export type OperationId = keyof operations;
