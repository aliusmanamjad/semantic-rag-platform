import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Source } from "@/lib/api/types";
import { AnswerPaper } from "./answer-paper";

const CHUNK = "11111111-2222-3333-4444-555555555555";
const OTHER = "99999999-8888-7777-6666-555555555555";

const sources: Source[] = [
  { document_name: "Building rules", page: 12, chunk_id: CHUNK, score: 0.9 },
  { document_name: "Uncited source", page: 3, chunk_id: OTHER, score: 0.5 },
];

describe("AnswerPaper", () => {
  it("renders headings, lists and numbered references", () => {
    render(
      <AnswerPaper
        content={`Overview:\n- first item [${CHUNK}]\n- second item\n1. numbered step`}
        sources={sources}
      />,
    );

    expect(screen.getByRole("heading", { name: "Overview" })).toBeInTheDocument();
    expect(screen.getByText("first item [1]")).toBeInTheDocument();
    expect(screen.getByText("second item")).toBeInTheDocument();
    expect(screen.getByText("numbered step")).toBeInTheDocument();
    const references = screen.getByRole("region", { name: "References" });
    expect(references).toHaveTextContent("[1] Building rules, p. 12");
    expect(references).not.toHaveTextContent("Uncited source");
  });

  it("renders markdown headings and merges wrapped lines into one paragraph", () => {
    render(<AnswerPaper content={"## Section\nfirst line\nsecond line"} sources={[]} />);

    expect(screen.getByRole("heading", { name: "Section" })).toBeInTheDocument();
    expect(screen.getByText("first line second line")).toBeInTheDocument();
  });

  it("omits the references section when nothing is cited", () => {
    render(<AnswerPaper content="Plain answer without citations." sources={sources} />);

    expect(screen.queryByRole("region", { name: "References" })).toBeNull();
  });
});
