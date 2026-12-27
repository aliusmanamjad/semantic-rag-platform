import type { BadgeProps } from "@/components/ui/badge";
import type { Document } from "@/lib/api/types";

export type DocumentStatus = Document["status"];
type StatusVariant = NonNullable<BadgeProps["variant"]>;

export const documentStatuses: DocumentStatus[] = [
  "DISCOVERED",
  "VALIDATING",
  "EXTRACTING",
  "OCR_PENDING",
  "OCR_PROCESSING",
  "NORMALIZING",
  "DUPLICATE_CHECK",
  "REVIEW_REQUIRED",
  "APPROVED",
  "CHUNKING",
  "EMBEDDING",
  "INDEXING",
  "INDEXED",
  "REJECTED",
  "FAILED",
];

const labels: Record<DocumentStatus, string> = {
  DISCOVERED: "Discovered",
  VALIDATING: "Validating",
  EXTRACTING: "Extracting",
  OCR_PENDING: "OCR pending",
  OCR_PROCESSING: "OCR processing",
  NORMALIZING: "Normalizing",
  DUPLICATE_CHECK: "Duplicate check",
  REVIEW_REQUIRED: "Review required",
  APPROVED: "Approved",
  CHUNKING: "Chunking",
  EMBEDDING: "Embedding",
  INDEXING: "Indexing",
  INDEXED: "Indexed",
  REJECTED: "Rejected",
  FAILED: "Failed",
};

const variants: Record<DocumentStatus, StatusVariant> = {
  DISCOVERED: "secondary",
  VALIDATING: "secondary",
  EXTRACTING: "secondary",
  OCR_PENDING: "warning",
  OCR_PROCESSING: "warning",
  NORMALIZING: "secondary",
  DUPLICATE_CHECK: "secondary",
  REVIEW_REQUIRED: "warning",
  APPROVED: "success",
  CHUNKING: "secondary",
  EMBEDDING: "secondary",
  INDEXING: "secondary",
  INDEXED: "success",
  REJECTED: "destructive",
  FAILED: "destructive",
};

export function documentStatusLabel(status: DocumentStatus): string {
  return labels[status] ?? status;
}

export function documentStatusVariant(status: DocumentStatus): StatusVariant {
  return variants[status] ?? "outline";
}

export function isTerminalDocumentStatus(status: DocumentStatus): boolean {
  return status === "INDEXED" || status === "REJECTED" || status === "FAILED";
}

export function shouldPollDocument(status: DocumentStatus): boolean {
  // REVIEW_REQUIRED waits for a human decision, so polling cannot change it.
  return !isTerminalDocumentStatus(status) && status !== "REVIEW_REQUIRED";
}
