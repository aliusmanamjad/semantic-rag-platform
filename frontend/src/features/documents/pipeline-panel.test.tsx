import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ProcessingJob } from "@/lib/api/types";
import { PipelineStepper } from "./pipeline-panel";

function job(step: string, status: ProcessingJob["status"], attempt = 1): ProcessingJob {
  return {
    id: `job-${step}-${attempt}`,
    version_id: "version-1",
    step,
    status,
    attempt,
    started_at: "2026-12-17T00:00:00Z",
    finished_at: "2026-12-17T00:00:02Z",
  };
}

describe("PipelineStepper", () => {
  it("shows real progress and step durations from the jobs", () => {
    render(<PipelineStepper jobs={[job("VALIDATE", "SUCCEEDED")]} status="EXTRACTING" />);

    expect(screen.getByText("1/8 steps · 13%")).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Pipeline progress" })).toHaveAttribute(
      "aria-valuenow",
      "13",
    );
    expect(screen.getByText("2.0 s")).toBeInTheDocument();
    expect(screen.getByText("Extract text")).toBeInTheDocument();
  });

  it("reports a completed pipeline for an indexed document", () => {
    render(<PipelineStepper jobs={[]} status="INDEXED" />);

    expect(screen.getByText("8/8 steps · 100%")).toBeInTheDocument();
  });

  it("shows the latest failed attempt with its error code", () => {
    const jobs = [
      { ...job("OCR", "FAILED", 1), error_code: "OLD_ERROR" },
      { ...job("OCR", "FAILED", 2), error_code: "OCR_TIMEOUT" },
    ];
    render(<PipelineStepper jobs={jobs} status="FAILED" />);

    expect(screen.getByText("OCR_TIMEOUT")).toBeInTheDocument();
    expect(screen.queryByText("OLD_ERROR")).toBeNull();
    expect(screen.getByText("attempt 2")).toBeInTheDocument();
  });
});
