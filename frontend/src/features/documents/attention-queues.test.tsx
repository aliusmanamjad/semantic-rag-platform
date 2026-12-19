import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { FailedJobPage, OcrAttentionPage } from "@/lib/api/types";
import { AttentionQueues } from "./attention-queues";

interface QueueState<T> {
  isPending: boolean;
  error: Error | null;
  data: T | undefined;
}

const state = vi.hoisted(() => ({
  ocr: { isPending: true, error: null, data: undefined } as QueueState<OcrAttentionPage>,
  failed: { isPending: true, error: null, data: undefined } as QueueState<FailedJobPage>,
}));

vi.mock("./use-attention-queues", () => ({
  useAttentionQueues: () => state,
}));

const ocrPage: OcrAttentionPage = {
  items: [
    {
      document_id: "doc-1",
      document_title: "Scanned notice",
      version_id: "v1",
      version_no: 2,
      document_status: "OCR_PROCESSING",
      version_status: "OCR_PROCESSING",
      page_count: 4,
      ocr_pages: 2,
      page_numbers: [1, 4],
      source_url: "https://lda.gop.pk/scanned",
      created_at: "2026-12-15T00:00:00Z",
    },
  ],
  total: 1,
  limit: 5,
  offset: 0,
};

const failedPage: FailedJobPage = {
  items: [
    {
      job_id: "j1",
      document_id: "doc-2",
      document_title: "Broken extract",
      version_id: "v2",
      version_no: 1,
      step: "EXTRACT",
      attempt: 2,
      error_code: "PYMUPDF_ERROR",
      error_message: "boom",
      finished_at: "2026-12-15T00:00:00Z",
      source_url: null,
    },
  ],
  total: 1,
  limit: 5,
  offset: 0,
};

beforeEach(() => {
  state.ocr = { isPending: false, error: null, data: ocrPage };
  state.failed = { isPending: false, error: null, data: failedPage };
});

describe("AttentionQueues", () => {
  it("links queue entries to the reviewer document pages", () => {
    render(<AttentionQueues basePath="/reviewer" />);

    expect(screen.getByRole("link", { name: /Scanned notice/ })).toHaveAttribute(
      "href",
      "/reviewer/documents/doc-1",
    );
    expect(screen.getByRole("link", { name: /Broken extract/ })).toHaveAttribute(
      "href",
      "/reviewer/documents/doc-2",
    );
    expect(screen.getByText("PYMUPDF_ERROR")).toBeInTheDocument();
  });

  it("shows empty states when both queues are clear", () => {
    state.ocr = { isPending: false, error: null, data: { ...ocrPage, items: [], total: 0 } };
    state.failed = { isPending: false, error: null, data: { ...failedPage, items: [], total: 0 } };

    render(<AttentionQueues />);

    expect(screen.getByText("No documents need OCR.")).toBeInTheDocument();
    expect(screen.getByText("No failed processing jobs.")).toBeInTheDocument();
  });
});
