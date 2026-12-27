import { describe, expect, it } from "vitest";
import { parseAnswer, stripCitations } from "./answer-format";

const CHUNK = "11111111-2222-3333-4444-555555555555";
const OTHER = "22222222-3333-4444-5555-666666666666";

describe("stripCitations", () => {
  it("removes chunk markers and keeps clean spacing around them", () => {
    expect(
      stripCitations(
        `The plot fee is 500 [${CHUNK}] per year.\nGround coverage is 60% [${OTHER}].`,
      ),
    ).toBe("The plot fee is 500 per year.\nGround coverage is 60%.");
  });

  it("handles stacked and fullwidth citation brackets", () => {
    expect(stripCitations(`Claim [${CHUNK}][${OTHER}], next ［${CHUNK}］.`)).toBe("Claim, next.");
  });
});

describe("parseAnswer", () => {
  it("parses paragraphs, markdown headings and nested lists", () => {
    const blocks = parseAnswer(
      [
        `## Rules [${CHUNK}]`,
        "First line",
        "second line.",
        "",
        "### Limits",
        `- Item one [${CHUNK}]`,
        "  - Nested item",
        "1. Step one",
        "2. Step two",
      ].join("\n"),
    );

    expect(blocks[0]).toEqual({ kind: "heading", level: 2, text: "Rules" });
    expect(blocks[1]).toEqual({ kind: "paragraph", text: "First line second line." });
    expect(blocks[2]).toEqual({ kind: "heading", level: 3, text: "Limits" });
    expect(blocks[3]).toEqual({
      kind: "list",
      ordered: false,
      items: [
        {
          text: "Item one",
          children: [
            {
              kind: "list",
              ordered: false,
              items: [{ text: "Nested item", children: [] }],
            },
          ],
        },
      ],
    });
    expect(blocks[4]).toEqual({
      kind: "list",
      ordered: true,
      items: [
        { text: "Step one", children: [] },
        { text: "Step two", children: [] },
      ],
    });
  });

  it("parses GFM tables with alignment rows and escaped pipes", () => {
    const blocks = parseAnswer(
      [
        "| Open space | Limit | Notes |",
        "| :--- | ---: | :---: |",
        `| 10 ft or more | 3 ft [${CHUNK}] | Pipe \\| inside |`,
        `| Under 10 ft | 1.5 ft [${OTHER}] |  |`,
      ].join("\n"),
    );

    expect(blocks).toEqual([
      {
        kind: "table",
        header: ["Open space", "Limit", "Notes"],
        rows: [
          ["10 ft or more", "3 ft", "Pipe | inside"],
          ["Under 10 ft", "1.5 ft", ""],
        ],
      },
    ]);
  });

  it("parses fenced chart and flow blocks", () => {
    const blocks = parseAnswer(
      [
        "Compare:",
        "```chart",
        `Open space 10 ft or more: 3 ft [${CHUNK}]`,
        `Open space under 10 ft: 1.5 ft [${OTHER}]`,
        "```",
        "",
        "```flow",
        `Submit drawings [${CHUNK}] -> Pay fee [${CHUNK}]`,
        `Receive approval [${OTHER}]`,
        "```",
      ].join("\n"),
    );

    expect(blocks[0]).toEqual({ kind: "paragraph", text: "Compare:" });
    expect(blocks[1]).toEqual({
      kind: "chart",
      items: [
        { label: "Open space 10 ft or more", value: "3 ft", numeric: 3 },
        { label: "Open space under 10 ft", value: "1.5 ft", numeric: 1.5 },
      ],
    });
    expect(blocks[2]).toEqual({
      kind: "flow",
      steps: ["Submit drawings", "Pay fee", "Receive approval"],
    });
  });

  it("unwraps markdown fences and keeps unknown code fences intact", () => {
    expect(parseAnswer("```markdown\n## Title\n- item\n```")).toEqual([
      { kind: "heading", level: 2, text: "Title" },
      { kind: "list", ordered: false, items: [{ text: "item", children: [] }] },
    ]);
    expect(parseAnswer('```json\n{"ok": true}\n```')).toEqual([
      { kind: "code", text: '{"ok": true}' },
    ]);
  });
});
