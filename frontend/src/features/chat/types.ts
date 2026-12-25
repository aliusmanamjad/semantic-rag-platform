import type { RagAnswer, Source } from "@/lib/api/types";

export type ChatMode = "authenticated" | "public";
export type ChatMessageStatus = "complete" | "incomplete" | "streaming";

export interface ChatMessageView {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  status: ChatMessageStatus;
  evidenceLevel?: RagAnswer["evidence_level"];
  confidence?: RagAnswer["confidence"];
  createdAt: string;
}
