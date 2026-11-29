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
});
