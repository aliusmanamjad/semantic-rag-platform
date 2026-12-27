import { http, HttpResponse } from "msw";
import type { ApiSchemas } from "@/lib/api/types";
import {
  mockAdminStats,
  mockApiClients,
  mockAuditLogs,
  mockConfig,
  mockConversations,
  mockDocumentDetail,
  mockDocuments,
  mockDuplicates,
  mockKnowledgeBases,
  mockMessages,
  mockUser,
  mockUsers,
} from "../fixtures";

type AdminStats = ApiSchemas["AdminStats"];
type AuditLog = ApiSchemas["AuditLog"];
type Document = ApiSchemas["Document"];
type DocumentDetail = ApiSchemas["DocumentDetail"];
type DocumentStatus = Document["status"];
type DuplicateCandidate = ApiSchemas["DuplicateCandidate"];
type DuplicateDecision = ApiSchemas["DuplicateDecision"];
type KnowledgeBase = ApiSchemas["KnowledgeBase"];
type KnowledgeBaseWrite = ApiSchemas["KnowledgeBaseWrite"];
type ProcessingJob = ApiSchemas["ProcessingJob"];
type User = ApiSchemas["User"];

const knowledgeBases = structuredClone(mockKnowledgeBases);
const documents = structuredClone(mockDocuments);
const duplicates = structuredClone(mockDuplicates);
const auditLogs = structuredClone(mockAuditLogs);
const users = structuredClone(mockUsers);
const apiClients = structuredClone(mockApiClients);
const details = new Map<string, DocumentDetail>();
let sequence = 1000;

function nextId(): string {
  sequence += 1;
  return `00000000-0000-4000-8000-${String(sequence).padStart(12, "0")}`;
}

function errorBody(code: string, message: string) {
  return { error: { code, message, request_id: nextId() } };
}

function notFound(label: string) {
  return HttpResponse.json(errorBody("NOT_FOUND", `${label} not found`), { status: 404 });
}

function badRequest(message: string) {
  return HttpResponse.json(errorBody("BAD_REQUEST", message), { status: 400 });
}

function conflict(message: string) {
  return HttpResponse.json(errorBody("CONFLICT", message), { status: 409 });
}

function paging(request: Request): { limit: number; offset: number } {
  const params = new URL(request.url).searchParams;
  const requestedLimit = Number(params.get("limit") ?? 20);
  const requestedOffset = Number(params.get("offset") ?? 0);
  const limit = Number.isFinite(requestedLimit) ? Math.min(Math.max(requestedLimit, 1), 100) : 20;
  const offset = Number.isFinite(requestedOffset) ? Math.max(requestedOffset, 0) : 0;
  return { limit, offset };
}

function paginate<T>(items: T[], request: Request) {
  const { limit, offset } = paging(request);
  return { items: items.slice(offset, offset + limit), total: items.length, limit, offset };
}

function findKnowledgeBase(id: string): KnowledgeBase | undefined {
  return knowledgeBases.find((item) => item.id === id);
}

function findDocument(id: string): Document | undefined {
  return documents.find((item) => item.id === id);
}

function findDuplicate(id: string): DuplicateCandidate | undefined {
  return duplicates.find((item) => item.id === id);
}

function accessLevel(value: unknown): KnowledgeBase["access_level"] {
  return value === "public" || value === "authenticated" ? value : "private";
}

function recordAudit(action: string, target: string): void {
  auditLogs.unshift({
    id: nextId(),
    actor_user_id: mockUser.id,
    action,
    target,
    created_at: new Date().toISOString(),
  });
}

const jobSteps: Partial<Record<DocumentStatus, string>> = {
  OCR_PENDING: "OCR",
  OCR_PROCESSING: "OCR",
  CHUNKING: "CHUNKING",
  EMBEDDING: "EMBEDDING",
  INDEXING: "INDEXING",
  DUPLICATE_CHECK: "DUPLICATE_CHECK",
};

function buildDetail(document: Document): DocumentDetail {
  const versionId = nextId();
  const succeeded = document.status === "INDEXED" || document.status === "APPROVED";
  const jobStatus: ProcessingJob["status"] =
    document.status === "FAILED" ? "FAILED" : succeeded ? "SUCCEEDED" : "RUNNING";
  return {
    document,
    provenance: {
      kind: document.source_url === undefined || document.source_url === null ? "upload" : "web",
      source_url: document.source_url ?? null,
      original_filename: document.filename,
      sha256: document.sha256 ?? null,
      discovered_at: document.created_at,
    },
    versions: [
      {
        id: versionId,
        version_no: 1,
        status: document.status,
        sha256: document.sha256,
        page_count: document.page_count,
        error_code: document.error_code ?? null,
        error_message: document.error_message ?? null,
        created_at: document.created_at,
      },
    ],
    jobs: [
      {
        id: nextId(),
        version_id: versionId,
        step: jobSteps[document.status] ?? "EXTRACT",
        status: jobStatus,
        attempt: 1,
        error_code: document.error_code ?? null,
        started_at: document.created_at,
        finished_at: jobStatus === "RUNNING" ? null : document.updated_at,
      },
    ],
    page_extractions:
      document.status === "OCR_PENDING" || document.status === "OCR_PROCESSING"
        ? [{ page_no: 1, class: "OCR_REQUIRED", method: "PYMUPDF", char_count: 2 }]
        : [],
  };
}

function detailFor(document: Document): DocumentDetail {
  if (
    document.id === mockDocumentDetail.document.id &&
    (document.archived_at === undefined || document.archived_at === null)
  ) {
    return structuredClone(mockDocumentDetail);
  }
  const cached = details.get(document.id);
  if (cached !== undefined) return cached;
  const detail = buildDetail(document);
  details.set(document.id, detail);
  return detail;
}

function currentStats(): AdminStats {
  const terminal = (status: DocumentStatus) =>
    status === "INDEXED" || status === "REJECTED" || status === "FAILED";
  const active = documents.filter(
    (item) => item.archived_at === undefined || item.archived_at === null,
  );
  return {
    ...mockAdminStats,
    documents_total: active.length,
    documents_indexed: active.filter((item) => item.status === "INDEXED").length,
    documents_pending: active.filter((item) => !terminal(item.status)).length,
    ocr_required: active.filter((item) => item.status.startsWith("OCR")).length,
    duplicate_candidates: duplicates.filter((item) => item.status === "PENDING").length,
    failed_jobs: active.filter((item) => item.status === "FAILED").length,
    recent_activity: auditLogs.slice(0, 10),
  };
}

export const catalogHandlers = [
  http.get("/api/v1/knowledge-bases", () => HttpResponse.json(knowledgeBases)),
  http.post("/api/v1/knowledge-bases", async ({ request }) => {
    const body = (await request.json()) as Partial<KnowledgeBaseWrite>;
    const created: KnowledgeBase = {
      id: nextId(),
      name: body.name ?? "New knowledge base",
      description: body.description ?? null,
      access_level: accessLevel(body.access_level),
      document_count: 0,
      created_at: new Date().toISOString(),
    };
    knowledgeBases.push(created);
    recordAudit("KB_CREATED", created.name);
    return HttpResponse.json(created, { status: 201 });
  }),
  http.get("/api/v1/knowledge-bases/:kb_id", ({ params }) => {
    const knowledgeBase = findKnowledgeBase(String(params.kb_id));
    return knowledgeBase === undefined
      ? notFound("Knowledge base")
      : HttpResponse.json(knowledgeBase);
  }),
  http.patch("/api/v1/knowledge-bases/:kb_id", async ({ params, request }) => {
    const knowledgeBase = findKnowledgeBase(String(params.kb_id));
    if (knowledgeBase === undefined) return notFound("Knowledge base");
    const body = (await request.json()) as Partial<KnowledgeBaseWrite>;
    knowledgeBase.name = body.name ?? knowledgeBase.name;
    knowledgeBase.description = body.description ?? null;
    knowledgeBase.access_level = accessLevel(body.access_level ?? knowledgeBase.access_level);
    return HttpResponse.json(knowledgeBase);
  }),
  http.delete("/api/v1/knowledge-bases/:kb_id", ({ params }) => {
    const index = knowledgeBases.findIndex((item) => item.id === String(params.kb_id));
    if (index < 0) return notFound("Knowledge base");
    const [removed] = knowledgeBases.splice(index, 1);
    recordAudit("KB_DELETED", removed?.name ?? String(params.kb_id));
    return new HttpResponse(null, { status: 204 });
  }),
  http.get("/api/v1/documents", ({ request }) => {
    const params = new URL(request.url).searchParams;
    const kbId = params.get("kb_id");
    const status = params.get("status");
    const includeArchived = params.get("include_archived") === "true";
    const filtered = documents.filter(
      (item) =>
        (kbId === null || item.kb_id === kbId) &&
        (status === null || item.status === status) &&
        (includeArchived || item.archived_at === undefined || item.archived_at === null),
    );
    return HttpResponse.json(paginate(filtered, request));
  }),
  http.post("/api/v1/documents", async ({ request }) => {
    const form = await request.formData();
    const file = form.get("file");
    const filename =
      typeof file === "object" && file !== null && "name" in file && typeof file.name === "string"
        ? file.name
        : "upload.pdf";
    const accepted: Document = {
      id: nextId(),
      kb_id: String(form.get("kb_id") ?? knowledgeBases[0]?.id ?? ""),
      title: filename.replace(/\.pdf$/i, ""),
      filename,
      status: "VALIDATING",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    // Acceptance is not success: the fixture stays non-terminal until a real backend confirms.
    documents.unshift(accepted);
    recordAudit("DOCUMENT_UPLOAD", filename);
    return HttpResponse.json(accepted, { status: 202 });
  }),
  http.post("/api/v1/documents/inbox-scan", () => {
    recordAudit("INBOX_SCAN", "inbox");
    return HttpResponse.json({ enqueued: 0 }, { status: 202 });
  }),
  http.get("/api/v1/documents/attention/ocr", () => {
    const scanned = documents.find((item) => item.filename === "scanned-appendix.pdf");
    const items =
      scanned === undefined
        ? []
        : [
            {
              document_id: scanned.id,
              document_title: scanned.title,
              version_id: nextId(),
              version_no: 1,
              document_status: scanned.status,
              version_status: scanned.status,
              page_count: scanned.page_count ?? null,
              ocr_pages: 2,
              page_numbers: [1, 3],
              source_url: scanned.source_url ?? null,
              created_at: scanned.created_at,
            },
          ];
    return HttpResponse.json({ items, total: items.length, limit: 20, offset: 0 });
  }),
  http.get("/api/v1/documents/attention/failed-jobs", () => {
    const broken = documents.find((item) => item.filename === "broken-scan.pdf");
    const items =
      broken === undefined
        ? []
        : [
            {
              job_id: nextId(),
              document_id: broken.id,
              document_title: broken.title,
              version_id: nextId(),
              version_no: 1,
              step: "EXTRACT",
              attempt: 2,
              error_code: broken.error_code ?? "EXTRACTION_FAILED",
              error_message: broken.error_message ?? null,
              finished_at: broken.updated_at,
              source_url: broken.source_url ?? null,
            },
          ];
    return HttpResponse.json({ items, total: items.length, limit: 20, offset: 0 });
  }),
  http.get("/api/v1/documents/:doc_id", ({ params }) => {
    const document = findDocument(String(params.doc_id));
    return document === undefined ? notFound("Document") : HttpResponse.json(detailFor(document));
  }),
  http.get("/api/v1/documents/:doc_id/versions", ({ params }) => {
    const document = findDocument(String(params.doc_id));
    return document === undefined
      ? notFound("Document")
      : HttpResponse.json(detailFor(document).versions);
  }),
  http.get("/api/v1/documents/:doc_id/jobs", ({ params }) => {
    const document = findDocument(String(params.doc_id));
    return document === undefined
      ? notFound("Document")
      : HttpResponse.json(detailFor(document).jobs);
  }),
  http.post("/api/v1/documents/:doc_id/reprocess", ({ params }) => {
    const document = findDocument(String(params.doc_id));
    if (document === undefined) return notFound("Document");
    if (document.archived_at !== undefined && document.archived_at !== null) {
      return conflict("Restore the document before reprocessing it.");
    }
    document.status = "VALIDATING";
    document.updated_at = new Date().toISOString();
    details.delete(document.id);
    recordAudit("DOCUMENT_REPROCESS", document.filename);
    return HttpResponse.json(document, { status: 202 });
  }),
  http.post("/api/v1/documents/:doc_id/retry", ({ params }) => {
    const document = findDocument(String(params.doc_id));
    if (document === undefined) return notFound("Document");
    if (document.archived_at !== undefined && document.archived_at !== null) {
      return conflict("Restore the document before retrying it.");
    }
    document.status = "VALIDATING";
    document.updated_at = new Date().toISOString();
    details.delete(document.id);
    recordAudit("DOCUMENT_RETRY", document.filename);
    return HttpResponse.json(document, { status: 202 });
  }),
  http.delete("/api/v1/documents/:doc_id", ({ params }) => {
    const document = findDocument(String(params.doc_id));
    if (document === undefined) return notFound("Document");
    if (document.archived_at !== undefined && document.archived_at !== null) {
      return conflict("The document is already archived.");
    }
    document.archived_at = new Date().toISOString();
    document.archived_by = mockUser.id;
    document.updated_at = document.archived_at;
    recordAudit("DOCUMENT_ARCHIVED", document.filename);
    return HttpResponse.json(document);
  }),
  http.post("/api/v1/documents/:doc_id/restore", ({ params }) => {
    const document = findDocument(String(params.doc_id));
    if (document === undefined) return notFound("Document");
    if (document.archived_at === undefined || document.archived_at === null) {
      return conflict("The document is not archived.");
    }
    document.archived_at = undefined;
    document.archived_by = undefined;
    document.updated_at = new Date().toISOString();
    recordAudit("DOCUMENT_RESTORED", document.filename);
    return HttpResponse.json(document);
  }),
  http.get("/api/v1/duplicates", ({ request }) => {
    const status = new URL(request.url).searchParams.get("status");
    const filtered = duplicates.filter((item) => status === null || item.status === status);
    return HttpResponse.json(paginate(filtered, request));
  }),
  http.post("/api/v1/duplicates/:candidate_id/decision", async ({ params, request }) => {
    const candidate = findDuplicate(String(params.candidate_id));
    if (candidate === undefined) return notFound("Duplicate candidate");
    const body = (await request.json()) as Partial<DuplicateDecision>;
    if (body.outcome !== "APPROVED" && body.outcome !== "REJECTED") {
      return badRequest("A decision outcome is required.");
    }
    candidate.status = body.outcome;
    recordAudit("DUPLICATE_DECISION", candidate.id);
    return HttpResponse.json(candidate);
  }),
  http.get("/api/v1/admin/config", () => HttpResponse.json(mockConfig)),
  http.get("/api/v1/admin/stats", () => HttpResponse.json(currentStats())),
  http.get("/api/v1/admin/chats", () => {
    const items = mockConversations.map((conversation) => ({
      id: conversation.id,
      title: conversation.title,
      owner_email: mockUser.email,
      public_session_id: null,
      message_count: conversation.message_count,
      last_message_at: conversation.updated_at,
      created_at: conversation.created_at,
    }));
    return HttpResponse.json({ items, total: items.length, limit: 20, offset: 0 });
  }),
  http.get("/api/v1/admin/chats/:conversation_id", ({ params }) => {
    const conversation = mockConversations.find((item) => item.id === params.conversation_id);
    if (conversation === undefined) return notFound("Conversation");
    return HttpResponse.json({
      conversation: {
        id: conversation.id,
        title: conversation.title,
        owner_email: mockUser.email,
        public_session_id: null,
        message_count: conversation.message_count,
        last_message_at: conversation.updated_at,
        created_at: conversation.created_at,
      },
      messages: mockMessages.map((message) => ({
        id: message.id,
        role: message.role === "assistant" ? "ASSISTANT" : "USER",
        content: message.content,
        source_count: message.sources.length,
        status: "COMPLETE",
        created_at: message.created_at,
      })),
    });
  }),
  http.get("/api/v1/users", ({ request }) => HttpResponse.json(paginate(users, request))),
  http.patch("/api/v1/users/:user_id", async ({ params, request }) => {
    const user = users.find((item) => item.id === String(params.user_id));
    if (user === undefined) return notFound("User");
    const body = (await request.json()) as { role?: User["role"]; is_active?: boolean };
    if (body.role === "admin" || body.role === "reviewer" || body.role === "user") {
      user.role = body.role;
    }
    if (typeof body.is_active === "boolean") user.is_active = body.is_active;
    recordAudit("USER_UPDATED", user.email);
    return HttpResponse.json(user);
  }),
  http.get("/api/v1/audit-logs", ({ request }) => {
    const params = new URL(request.url).searchParams;
    const action = params.get("action");
    const target = params.get("target");
    const filtered: AuditLog[] = auditLogs.filter(
      (item) =>
        (action === null || item.action === action) && (target === null || item.target === target),
    );
    return HttpResponse.json(paginate(filtered, request));
  }),
  http.get("/api/v1/api-clients", () => HttpResponse.json(apiClients)),
  http.post("/api/v1/api-clients", async ({ request }) => {
    const body = (await request.json()) as { name?: unknown; kb_ids?: unknown };
    const created: ApiSchemas["ApiClient"] = {
      id: nextId(),
      name: typeof body.name === "string" ? body.name : "New client",
      kb_ids: Array.isArray(body.kb_ids)
        ? body.kb_ids.filter((id): id is string => typeof id === "string")
        : [],
      created_at: new Date().toISOString(),
    };
    apiClients.push(created);
    recordAudit("API_CLIENT_CREATED", created.name);
    return HttpResponse.json({ ...created, key: "mock-key-never-real" }, { status: 201 });
  }),
  http.delete("/api/v1/api-clients/:client_id", ({ params }) => {
    const client = apiClients.find((item) => item.id === String(params.client_id));
    if (client === undefined) return notFound("API client");
    if (client.revoked_at === undefined || client.revoked_at === null) {
      client.revoked_at = new Date().toISOString();
      recordAudit("API_CLIENT_REVOKED", client.name);
    }
    return new HttpResponse(null, { status: 204 });
  }),
  http.get("/health", () => HttpResponse.json({ status: "ok" })),
  http.get("/ready", () =>
    HttpResponse.json({ status: "ready", checks: { knowledgeBases: knowledgeBases.length } }),
  ),
];
