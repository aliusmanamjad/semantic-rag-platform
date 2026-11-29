import { http, HttpResponse } from "msw";
import { publicChatEnabled } from "@/lib/config";
import type { ApiSchemas, RagQuery } from "@/lib/api/types";
import { mockConversations, mockMessages, mockRagAnswer, mockSources } from "../fixtures";

type Conversation = ApiSchemas["Conversation"];
type Message = ApiSchemas["Message"];

const conversations: Conversation[] = structuredClone(mockConversations);
const messagesByConversation = new Map<string, Message[]>([
  [mockConversations[0]?.id ?? "", structuredClone(mockMessages)],
]);
let sequence = 100;

function nextId(): string {
  sequence += 1;
  return `00000000-0000-4000-8000-${String(sequence).padStart(12, "0")}`;
}

function page<T>(items: T[]) {
  return { items, total: items.length, limit: 20, offset: 0 };
}

function findConversation(id: string | null | undefined): Conversation | undefined {
  return conversations.find((conversation) => conversation.id === id);
}

function titleFromQuestion(question: string): string {
  const normalized = question.trim().replaceAll(/\s+/g, " ");
  return normalized.length > 60 ? `${normalized.slice(0, 57)}…` : normalized;
}

function rememberQuestion(conversation: Conversation | undefined, question: string): void {
  if (conversation === undefined) return;
  if (conversation.message_count === 0 && conversation.title === "New conversation") {
    conversation.title = titleFromQuestion(question);
  }
}

function appendMessage(
  conversation: Conversation,
  role: Message["role"],
  content: string,
  sources: Message["sources"],
): void {
  const now = new Date().toISOString();
  const list = messagesByConversation.get(conversation.id) ?? [];
  list.push({ id: nextId(), role, content, sources, status: "complete", created_at: now });
  messagesByConversation.set(conversation.id, list);
  conversation.message_count = list.length;
  conversation.updated_at = now;
}

async function readQuery(request: Request): Promise<RagQuery> {
  const body = (await request.json()) as Partial<RagQuery>;
  return {
    question: typeof body.question === "string" ? body.question : "Question",
    conversation_id: typeof body.conversation_id === "string" ? body.conversation_id : null,
  };
}

interface StreamFixture {
  events: unknown[];
  delayMs: number;
  answer?: ApiSchemas["RagAnswer"];
}

function fixtureFor(question: string): StreamFixture {
  const normalized = question.trim().toLowerCase();
  const answer = {
    ...mockRagAnswer,
    answer: `Mock answer to “${question.trim()}” — connect the backend for a grounded response.`,
    sources: mockSources,
  };
  if (normalized.startsWith("/error")) {
    return {
      events: [
        { type: "token", delta: "Mock stream failed. " },
        { type: "error", code: "SERVICE_UNAVAILABLE", message: "Mock model unavailable" },
      ],
      delayMs: 60,
    };
  }
  if (normalized.startsWith("/abort")) {
    return {
      events: [
        { type: "sources", sources: mockSources },
        { type: "token", delta: "Partial mock answer" },
        {
          type: "done",
          answer,
        },
      ],
      delayMs: 900,
      answer,
    };
  }
  return {
    answer,
    events: [
      { type: "sources", sources: mockSources },
      { type: "token", delta: "Mock answer" },
      { type: "token", delta: " — connect the backend for a grounded response." },
      { type: "done", answer },
    ],
    delayMs: 80,
  };
}

function isDoneEvent(event: unknown): boolean {
  return typeof event === "object" && event !== null && "type" in event && event.type === "done";
}

function sseStream(
  fixture: StreamFixture,
  signal: AbortSignal,
  onDone?: () => void,
): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  let index = 0;
  let timer: ReturnType<typeof setTimeout> | undefined;
  return new ReadableStream<Uint8Array>({
    start(controller) {
      const push = () => {
        if (signal.aborted || index >= fixture.events.length) {
          controller.close();
          return;
        }
        const event = fixture.events[index];
        index += 1;
        controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`));
        if (isDoneEvent(event)) onDone?.();
        timer = setTimeout(push, fixture.delayMs);
      };
      push();
    },
    cancel() {
      if (timer !== undefined) clearTimeout(timer);
    },
  });
}

function errorBody(code: string, message: string) {
  return {
    error: { code, message, request_id: "00000000-0000-4000-8000-000000000099" },
  };
}

// Dev-only mirror: MSW synthetic Set-Cookie may not reach the browser cookie jar.
function mirrorSessionForProxy(sessionId: string): void {
  if (typeof document === "undefined") return;
  document.cookie = `pubsid=${sessionId}; path=/; SameSite=Lax`;
}

export const chatHandlers = [
  http.get("/api/v1/conversations", () => HttpResponse.json(page(conversations))),
  http.post("/api/v1/conversations", async ({ request }) => {
    const body = (await request.json()) as { title?: unknown };
    const created: Conversation = {
      id: nextId(),
      title:
        typeof body.title === "string" && body.title.trim() !== ""
          ? body.title
          : "New conversation",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      message_count: 0,
    };
    conversations.unshift(created);
    messagesByConversation.set(created.id, []);
    return HttpResponse.json(created, { status: 201 });
  }),
  http.get("/api/v1/conversations/{conversation_id}", ({ params }) => {
    const conversation = findConversation(String(params.conversation_id));
    return conversation === undefined
      ? HttpResponse.json(errorBody("NOT_FOUND", "Conversation not found"), { status: 404 })
      : HttpResponse.json(conversation);
  }),
  http.patch("/api/v1/conversations/{conversation_id}", async ({ params, request }) => {
    const conversation = findConversation(String(params.conversation_id));
    if (conversation === undefined) {
      return HttpResponse.json(errorBody("NOT_FOUND", "Conversation not found"), { status: 404 });
    }
    const body = (await request.json()) as { title?: unknown };
    if (typeof body.title === "string" && body.title.trim() !== "") conversation.title = body.title;
    return HttpResponse.json(conversation);
  }),
  http.delete("/api/v1/conversations/{conversation_id}", ({ params }) => {
    const index = conversations.findIndex((item) => item.id === String(params.conversation_id));
    if (index < 0) {
      return HttpResponse.json(errorBody("NOT_FOUND", "Conversation not found"), { status: 404 });
    }
    conversations.splice(index, 1);
    messagesByConversation.delete(String(params.conversation_id));
    return new HttpResponse(null, { status: 204 });
  }),
  http.get(/\/api\/v1\/conversations\/[^/]+\/messages$/, ({ request }) => {
    const id = decodeURIComponent(new URL(request.url).pathname.split("/").at(-2) ?? "");
    if (findConversation(id) === undefined) {
      return HttpResponse.json(errorBody("NOT_FOUND", "Conversation not found"), { status: 404 });
    }
    return HttpResponse.json(page(messagesByConversation.get(id) ?? []));
  }),
  http.post("/api/v1/rag/chat", async ({ request }) => {
    const query = await readQuery(request);
    const conversation = findConversation(query.conversation_id);
    const fixture = fixtureFor(query.question);
    rememberQuestion(conversation, query.question);
    if (conversation !== undefined) appendMessage(conversation, "user", query.question, []);
    return new HttpResponse(
      sseStream(fixture, request.signal, () => {
        if (conversation !== undefined && fixture.answer !== undefined) {
          appendMessage(conversation, "assistant", fixture.answer.answer, fixture.answer.sources);
        }
      }),
      { headers: { "Content-Type": "text/event-stream" } },
    );
  }),
  http.post("/api/v1/public/sessions", ({ cookies }) => {
    if (!publicChatEnabled) {
      return HttpResponse.json(errorBody("NOT_FOUND", "Public chat disabled"), { status: 404 });
    }
    const sessionId = typeof cookies.pubsid === "string" ? cookies.pubsid : nextId();
    mirrorSessionForProxy(sessionId);
    return HttpResponse.json(
      { expires_at: new Date(Date.now() + 86_400_000).toISOString() },
      {
        status: 201,
        headers: {
          "Set-Cookie": `pubsid=${sessionId}; Path=/; HttpOnly; SameSite=Lax`,
        },
      },
    );
  }),
  http.post("/api/v1/public/chat", async ({ request, cookies }) => {
    if (!publicChatEnabled || typeof cookies.pubsid !== "string") {
      return HttpResponse.json(errorBody("UNAUTHORIZED", "Public session required"), {
        status: 401,
      });
    }
    const query = await readQuery(request);
    return new HttpResponse(sseStream(fixtureFor(query.question), request.signal), {
      headers: { "Content-Type": "text/event-stream" },
    });
  }),
];
