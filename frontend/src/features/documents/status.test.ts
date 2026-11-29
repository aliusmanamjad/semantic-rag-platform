import { describe, expect, it } from "vitest";
import {
  documentStatuses,
  documentStatusLabel,
  documentStatusVariant,
  isTerminalDocumentStatus,
  shouldPollDocument,
} from "./status";

describe("document status mapping", () => {
  it("renders a label and badge variant for every lifecycle state", () => {
    expect(documentStatuses).toHaveLength(15);
    for (const status of documentStatuses) {
      expect(documentStatusLabel(status).length).toBeGreaterThan(0);
      expect(documentStatusVariant(status)).toBeTruthy();
    }
    expect(documentStatusLabel("OCR_PENDING")).toBe("OCR pending");
    expect(documentStatusVariant("FAILED")).toBe("destructive");
    expect(documentStatusVariant("INDEXED")).toBe("success");
  });

  it("polls only non-terminal states", () => {
    for (const status of documentStatuses) {
      expect(shouldPollDocument(status)).toBe(!isTerminalDocumentStatus(status));
    }
    expect(isTerminalDocumentStatus("INDEXED")).toBe(true);
    expect(isTerminalDocumentStatus("REJECTED")).toBe(true);
    expect(isTerminalDocumentStatus("FAILED")).toBe(true);
    expect(isTerminalDocumentStatus("REVIEW_REQUIRED")).toBe(false);
  });
});
