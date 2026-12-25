import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Source } from "@/lib/api/types";
import { AnswerContent } from "./answer-content";
import { SourceList } from "./source-list";

const CHUNK = "11111111-2222-3333-4444-555555555555";

describe("AnswerContent", () => {
  it("renders WhatsApp-style hierarchy with tables, charts and flows", () => {
    const { container } = render(
      <AnswerContent
        content={[
          `## Limits [${CHUNK}]`,
          "Short intro.",
          "",
          `- First point [${CHUNK}]`,
          "  - Nested detail",
          "- Second point",
          "",
          "| Case | Limit |",
          "| --- | --- |",
          `| Open space 10 ft or more | 3 ft [${CHUNK}] |`,
          `| Open space under 10 ft | 1.5 ft [${CHUNK}] |`,
          "",
          "```chart",
          `Open space 10 ft or more: 3 ft [${CHUNK}]`,
          `Open space under 10 ft: 1.5 ft [${CHUNK}]`,
          "```",
          "",
          "```flow",
          `Submit drawings [${CHUNK}] -> Pay fee [${CHUNK}] -> Receive approval [${CHUNK}]`,
          "```",
        ].join("\n")}
      />,
    );

    expect(screen.getByRole("heading", { level: 3, name: "Limits" })).toBeInTheDocument();
    expect(screen.getByText("Short intro.")).toBeInTheDocument();
    expect(screen.getByText("First point")).toBeInTheDocument();
    expect(screen.getByText("Nested detail")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Nested detail" })).not.toBeInTheDocument();

    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Case" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "3 ft" })).toBeInTheDocument();

    const chart = screen.getByRole("figure", { name: "Chart" });
    expect(within(chart).getByText("Open space 10 ft or more")).toBeInTheDocument();
    expect(within(chart).getByText("3 ft")).toBeInTheDocument();
    const bars = chart.querySelectorAll<HTMLElement>("[aria-hidden='true'] > div");
    expect(bars).toHaveLength(2);
    expect(bars[0]?.style.width).toBe("100%");
    expect(bars[1]?.style.width).toBe("50%");

    const flow = screen.getByRole("figure", { name: "Flow" });
    expect(within(flow).getAllByRole("listitem")).toHaveLength(3);
    expect(within(flow).getByText("Submit drawings")).toBeInTheDocument();
    expect(within(flow).getByText("Pay fee")).toBeInTheDocument();
    expect(within(flow).getByText("Receive approval")).toBeInTheDocument();

    expect(container).not.toHaveTextContent(CHUNK);
  });

  it("renders multi-level headings", () => {
    render(<AnswerContent content={"### Subheading\nBody text."} />);

    expect(screen.getByRole("heading", { level: 4, name: "Subheading" })).toBeInTheDocument();
    expect(screen.getByText("Body text.")).toBeInTheDocument();
  });
});

describe("SourceList", () => {
  const sources: Source[] = [
    { document_name: "Building rules.pdf", page: 5, chunk_id: "a1", score: 0.9 },
    { document_name: "Building rules.pdf", page: 2, chunk_id: "a2", score: 0.8 },
    { document_name: "Building rules.pdf", page: 5, chunk_id: "a3", score: 0.7 },
    { document_name: "Zoning.pdf", page: 1, chunk_id: "a4", score: 0.6 },
  ];

  it("lists each document once with its page numbers", () => {
    render(<SourceList sources={sources} />);

    expect(screen.getByRole("list", { name: "Sources" })).toBeInTheDocument();
    expect(screen.getAllByText("Building rules.pdf")).toHaveLength(1);
    expect(screen.getByLabelText("Source: Building rules.pdf, pages 2, 5")).toHaveTextContent(
      "Building rules.pdf — pp. 2, 5",
    );
    expect(screen.getByLabelText("Source: Zoning.pdf, page 1")).toHaveTextContent(
      "Zoning.pdf — p. 1",
    );
  });

  it("renders nothing when there are no sources", () => {
    const { container } = render(<SourceList sources={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});
