import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { PageExtraction } from "@/lib/api/types";
import { OcrAttentionCard } from "./ocr-attention-card";

function page(pageNo: number, pageClass: PageExtraction["class"]): PageExtraction {
  return { page_no: pageNo, class: pageClass, method: "PYMUPDF", char_count: 10 };
}

describe("OcrAttentionCard", () => {
  it("lists only the pages that need OCR", () => {
    render(
      <OcrAttentionCard
        pages={[page(1, "OCR_REQUIRED"), page(2, "NATIVE"), page(3, "UNCERTAIN")]}
      />,
    );

    expect(screen.getByText("Pages 1, 3 of 3")).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "1" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "3" })).toBeInTheDocument();
    expect(screen.queryByRole("cell", { name: "2" })).not.toBeInTheDocument();
  });

  it("reports a clean extraction", () => {
    render(<OcrAttentionCard pages={[page(1, "NATIVE")]} />);

    expect(screen.getByText("No pages need OCR.")).toBeInTheDocument();
  });
});
