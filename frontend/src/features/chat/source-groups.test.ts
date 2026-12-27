import { describe, expect, it } from "vitest";
import type { Source } from "@/lib/api/types";
import { groupSources, pagesLabel, sourceAriaLabel } from "./source-groups";

const sources: Source[] = [
  { document_name: "Bye-laws.pdf", page: 5, chunk_id: "c1", score: 0.9 },
  { document_name: "Other.pdf", page: 1, chunk_id: "c2", score: 0.8 },
  { document_name: "Bye-laws.pdf", page: 2, chunk_id: "c3", score: 0.7 },
  { document_name: "Bye-laws.pdf", page: 5, chunk_id: "c4", score: 0.6 },
];

describe("source grouping", () => {
  it("groups a document once and sorts unique pages", () => {
    const groups = groupSources(sources);

    expect(groups).toEqual([
      { documentName: "Bye-laws.pdf", pages: [2, 5] },
      { documentName: "Other.pdf", pages: [1] },
    ]);
  });

  it("formats page labels and accessible source labels", () => {
    const [multi, single] = groupSources(sources);

    expect(multi && sourceAriaLabel(multi)).toBe("Source: Bye-laws.pdf, pages 2, 5");
    expect(single && sourceAriaLabel(single)).toBe("Source: Other.pdf, page 1");
    expect(pagesLabel([])).toBe("");
    expect(pagesLabel([2, 5])).toBe("pp. 2, 5");
  });

  it("falls back to a placeholder for unnamed documents", () => {
    expect(groupSources([{ document_name: "  ", page: 4, chunk_id: "c5", score: 0.5 }])).toEqual([
      { documentName: "Untitled document", pages: [4] },
    ]);
  });
});
