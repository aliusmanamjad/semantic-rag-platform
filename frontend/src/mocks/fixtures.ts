import type { ApiSchemas } from "@/lib/api/types";

// Dev/test contract fixtures only. Never used in production builds (D-021).
type User = ApiSchemas["User"];
type KnowledgeBase = ApiSchemas["KnowledgeBase"];
type Document = ApiSchemas["Document"];
type DocumentDetail = ApiSchemas["DocumentDetail"];
type DuplicateCandidate = ApiSchemas["DuplicateCandidate"];
type AdminStats = ApiSchemas["AdminStats"];
type ConfigSummary = ApiSchemas["ConfigSummary"];
type Conversation = ApiSchemas["Conversation"];
type Message = ApiSchemas["Message"];
type RagAnswer = ApiSchemas["RagAnswer"];
type Source = ApiSchemas["Source"];
type ApiClient = ApiSchemas["ApiClient"];
type AuditLog = ApiSchemas["AuditLog"];

const timestamp = "2026-11-28T10:00:00Z";

export const mockUser: User = {
  id: "00000000-0000-4000-8000-000000000001",
  email: "admin@example.invalid",
  role: "admin",
  is_active: true,
  created_at: timestamp,
};

export const mockOtherUser: User = {
  id: "00000000-0000-4000-8000-000000000002",
  email: "analyst@example.invalid",
  role: "user",
  is_active: true,
  created_at: timestamp,
};

export const mockReviewerUser: User = {
  id: "00000000-0000-4000-8000-000000000003",
  email: "reviewer@example.invalid",
  role: "reviewer",
  is_active: true,
  created_at: timestamp,
};

// The signed-in admin is intentionally first so the mock UI can prove that
// self-edit is disabled while other accounts remain editable.
export const mockUsers: User[] = [mockUser, mockReviewerUser, mockOtherUser];

export const mockKnowledgeBases: KnowledgeBase[] = [
  {
    id: "00000000-0000-4000-8000-000000000010",
    name: "Product manuals",
    description: "Example KB fixture",
    access_level: "authenticated",
    document_count: 2,
    created_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000012",
    name: "Public handbook",
    description: "Available without signing in",
    access_level: "public",
    document_count: 1,
    created_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000013",
    name: "Internal policies",
    description: null,
    access_level: "private",
    document_count: 0,
    created_at: timestamp,
  },
];

export const mockDocuments: Document[] = [
  {
    id: "00000000-0000-4000-8000-000000000020",
    kb_id: "00000000-0000-4000-8000-000000000010",
    title: "Getting started",
    filename: "getting-started.pdf",
    status: "INDEXED",
    sha256: "fixture-sha-256",
    page_count: 4,
    active_version_id: "00000000-0000-4000-8000-000000000021",
    created_at: timestamp,
    updated_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000022",
    kb_id: "00000000-0000-4000-8000-000000000010",
    title: "Processing example",
    filename: "upload-example.pdf",
    status: "VALIDATING",
    created_at: timestamp,
    updated_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000025",
    kb_id: "00000000-0000-4000-8000-000000000012",
    title: "Scanned appendix",
    filename: "scanned-appendix.pdf",
    status: "OCR_PENDING",
    page_count: 6,
    created_at: timestamp,
    updated_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000026",
    kb_id: "00000000-0000-4000-8000-000000000010",
    title: "Possible duplicate",
    filename: "possible-duplicate.pdf",
    status: "REVIEW_REQUIRED",
    page_count: 3,
    created_at: timestamp,
    updated_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000027",
    kb_id: "00000000-0000-4000-8000-000000000010",
    title: "Broken scan",
    filename: "broken-scan.pdf",
    status: "FAILED",
    error_code: "EXTRACTION_FAILED",
    error_message: "Fixture: no extractable text was found.",
    created_at: timestamp,
    updated_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000028",
    kb_id: "00000000-0000-4000-8000-000000000010",
    title: "Retired manual",
    filename: "retired-manual.pdf",
    status: "INDEXED",
    page_count: 2,
    created_at: timestamp,
    updated_at: timestamp,
    archived_at: "2026-11-27T09:00:00Z",
    archived_by: "00000000-0000-4000-8000-000000000001",
  },
];

export const mockDocumentDetail: DocumentDetail = {
  document: mockDocuments[0] as Document,
  provenance: {
    kind: "upload",
    source_url: null,
    original_filename: "getting-started.pdf",
    sha256: "fixture-sha-256",
    discovered_at: timestamp,
  },
  versions: [
    {
      id: "00000000-0000-4000-8000-000000000021",
      version_no: 1,
      status: "INDEXED",
      sha256: "fixture-sha-256",
      page_count: 4,
      created_at: timestamp,
    },
  ],
  jobs: [
    {
      id: "00000000-0000-4000-8000-000000000031",
      version_id: "00000000-0000-4000-8000-000000000021",
      step: "INDEXING",
      status: "SUCCEEDED",
      attempt: 1,
      started_at: timestamp,
      finished_at: timestamp,
    },
  ],
  page_extractions: [
    { page_no: 1, class: "NATIVE", method: "PYMUPDF", char_count: 812 },
    {
      page_no: 2,
      class: "OCR_REQUIRED",
      method: "PYMUPDF",
      char_count: 3,
      ocr_engine: "tesseract",
    },
  ],
};

export const mockDuplicates: DuplicateCandidate[] = [
  {
    id: "00000000-0000-4000-8000-000000000040",
    source_version_id: "00000000-0000-4000-8000-000000000021",
    matched_version_id: "00000000-0000-4000-8000-000000000023",
    source_title: "Getting started",
    matched_title: "Getting started (copy)",
    level: "L3_NEAR",
    score: 0.91,
    status: "PENDING",
    created_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000041",
    source_version_id: "00000000-0000-4000-8000-000000000024",
    matched_version_id: "00000000-0000-4000-8000-000000000021",
    source_title: "Manual v2",
    matched_title: "Getting started",
    level: "L1_EXACT",
    score: 1,
    status: "APPROVED",
    created_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000042",
    source_version_id: "00000000-0000-4000-8000-000000000025",
    matched_version_id: "00000000-0000-4000-8000-000000000021",
    source_title: "Similar topic",
    matched_title: "Getting started",
    level: "L2_CONTENT",
    score: 0.74,
    status: "REJECTED",
    created_at: timestamp,
  },
];

export const mockAuditLogs: AuditLog[] = [
  {
    id: "00000000-0000-4000-8000-000000000050",
    actor_user_id: mockUser.id,
    action: "DOCUMENT_UPLOAD",
    target: "upload-example.pdf",
    created_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000051",
    actor_user_id: mockUser.id,
    action: "DUPLICATE_DECISION",
    target: "00000000-0000-4000-8000-000000000041",
    created_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000052",
    actor_user_id: mockUser.id,
    action: "DUPLICATE_DECISION",
    target: "00000000-0000-4000-8000-000000000042",
    created_at: timestamp,
  },
];

export const mockAdminStats: AdminStats = {
  documents_total: 5,
  documents_indexed: 1,
  documents_pending: 3,
  ocr_required: 1,
  duplicate_candidates: 1,
  failed_jobs: 1,
  chunks: 12,
  embeddings: 12,
  conversations_total: 3,
  conversations_active: 1,
  chat_users: 2,
  messages_total: 8,
  assistant_messages: 4,
  incomplete_messages: 0,
  answers_with_sources: 3,
  top_documents: [{ document_name: "getting-started.pdf", citations: 3 }],
  average_latency_ms: 1240,
  average_first_token_ms: 380,
  recent_activity: mockAuditLogs,
};

export const mockConfig: ConfigSummary = {
  embedding_model: "intfloat/multilingual-e5-small",
  embedding_dim: 384,
  chunking_strategy: "recursive_character",
  chunk_size_chars: 1000,
  chunk_overlap_chars: 150,
  chunk_separators: ["\n\n", "\n", ". ", " "],
  retrieval_top_k: 5,
  retrieval_min_score: 0.83,
  keyword_search_enabled: true,
  rerank_enabled: false,
  llm_provider: "openai_compatible",
  llm_model: "qwen3:8b",
};

export const mockConversations: Conversation[] = [
  {
    id: "00000000-0000-4000-8000-000000000060",
    title: "Example conversation",
    created_at: timestamp,
    updated_at: timestamp,
    message_count: 2,
  },
];

export const mockSources: Source[] = [
  {
    document_name: "getting-started.pdf",
    page: 2,
    chunk_id: "00000000-0000-4000-8000-000000000070",
    score: 0.82,
  },
];

export const mockMessages: Message[] = [
  {
    id: "00000000-0000-4000-8000-000000000061",
    role: "user",
    content: "How do I get started?",
    sources: [],
    status: "complete",
    created_at: timestamp,
  },
  {
    id: "00000000-0000-4000-8000-000000000062",
    role: "assistant",
    content: "Mock answer — connect the backend for a grounded response.",
    sources: mockSources,
    status: "complete",
    created_at: timestamp,
  },
];

export const mockRagAnswer: RagAnswer = {
  answer: "Mock answer — connect the backend for a grounded response.",
  sources: mockSources,
  evidence_level: "GROUNDED",
  confidence: "HIGH",
  retrieval_meta: { top_k: 5, mock: true },
};

export const mockApiClients: ApiClient[] = [
  {
    id: "00000000-0000-4000-8000-000000000080",
    name: "Example integration",
    kb_ids: [mockKnowledgeBases[0]?.id ?? ""],
    created_at: timestamp,
  },
];
