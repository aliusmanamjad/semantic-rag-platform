import { describe, expect, it } from "vitest";
import { queryKeys } from "./query-keys";

describe("queryKeys", () => {
  it("keeps static keys stable", () => {
    expect(queryKeys.me).toEqual(["auth", "me"]);
    expect(queryKeys.knowledgeBases).toEqual(["knowledge-bases"]);
  });

  it("includes filters and resource ids", () => {
    expect(queryKeys.documents({ kb_id: "kb-1", status: "INDEXED" })).toEqual([
      "documents",
      { kb_id: "kb-1", status: "INDEXED" },
    ]);
    expect(queryKeys.messages("conv-1")).toEqual(["conversations", "conv-1", "messages"]);
  });

  it("keeps every parametric key under its invalidation root", () => {
    expect(queryKeys.documents({})).toEqual([...queryKeys.documentsRoot, {}]);
    expect(queryKeys.document("doc-1")).toEqual([...queryKeys.documentsRoot, "doc-1"]);
    expect(queryKeys.documentVersions("doc-1")).toEqual([
      ...queryKeys.documentsRoot,
      "doc-1",
      "versions",
    ]);
    expect(queryKeys.duplicates({ status: "PENDING" })).toEqual([
      ...queryKeys.duplicatesRoot,
      { status: "PENDING" },
    ]);
    expect(queryKeys.users({})).toEqual([...queryKeys.usersRoot, {}]);
    expect(queryKeys.auditLogs({})).toEqual([...queryKeys.auditLogsRoot, {}]);
    expect(queryKeys.conversations({})).toEqual([...queryKeys.conversationsRoot, {}]);
    expect(queryKeys.conversation("conv-1")).toEqual([...queryKeys.conversationsRoot, "conv-1"]);
    expect(queryKeys.messages("conv-1")).toEqual([
      ...queryKeys.conversationsRoot,
      "conv-1",
      "messages",
    ]);
    expect(queryKeys.knowledgeBase("kb-1")).toEqual([...queryKeys.knowledgeBases, "kb-1"]);
  });
});
