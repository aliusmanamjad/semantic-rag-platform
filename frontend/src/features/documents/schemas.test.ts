import { describe, expect, it } from "vitest";
import { maxUploadBytes } from "@/lib/config";
import { uploadSchema } from "./schemas";

function pdf(name = "manual.pdf"): File {
  return new File(["%PDF-1.4 fixture"], name, { type: "application/pdf" });
}

describe("upload schema", () => {
  it("accepts a PDF with a knowledge base", () => {
    const result = uploadSchema.safeParse({ kb_id: "kb-1", file: pdf() });
    expect(result.success).toBe(true);
  });

  it("rejects non-PDF files and missing fields", () => {
    const result = uploadSchema.safeParse({
      kb_id: "",
      file: new File(["text"], "notes.txt", { type: "text/plain" }),
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues.map((issue) => issue.message)).toEqual(
        expect.arrayContaining(["Choose a knowledge base", "Only PDF files are supported."]),
      );
    }
  });

  it("rejects files above the configured size limit", () => {
    const file = pdf("large.pdf");
    Object.defineProperty(file, "size", { value: maxUploadBytes + 1 });
    const result = uploadSchema.safeParse({ kb_id: "kb-1", file });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues.map((issue) => issue.message)).toContain(
        "The file is larger than the upload limit.",
      );
    }
  });
});
