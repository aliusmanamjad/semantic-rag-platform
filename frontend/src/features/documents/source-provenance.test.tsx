import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SourceProvenance } from "./source-provenance";

const base = {
  original_filename: "notice.pdf",
  sha256: "abc123",
  discovered_at: "2026-12-10T00:00:00Z",
};

describe("SourceProvenance", () => {
  it("links the website source and identifies the original", () => {
    render(
      <SourceProvenance
        provenance={{ ...base, kind: "web", source_url: "https://lda.gop.pk/notice" }}
      />,
    );

    expect(screen.getByText("Website")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "https://lda.gop.pk/notice" })).toHaveAttribute(
      "href",
      "https://lda.gop.pk/notice",
    );
    expect(screen.getByText("notice.pdf")).toBeInTheDocument();
    expect(screen.getByText("abc123")).toBeInTheDocument();
  });

  it("shows an upload without a source link", () => {
    render(<SourceProvenance provenance={{ ...base, kind: "upload", source_url: null }} />);

    expect(screen.getByText("Upload")).toBeInTheDocument();
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });
});
