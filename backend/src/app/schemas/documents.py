from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import DocumentStatus, JobStatus, JobStep, PageClass


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kb_id: uuid.UUID
    title: str
    filename: str
    source_url: str | None = None
    status: DocumentStatus
    sha256: str | None = None
    page_count: int | None = None
    active_version_id: uuid.UUID | None = None
    error_code: str | None = None
    error_message: str | None = None
    archived_at: datetime | None = None
    archived_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class DocumentPage(BaseModel):
    items: list[DocumentRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


class ChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    seq: int
    text: str
    page_start: int
    page_end: int


class ChunkSummary(BaseModel):
    """Chunking statistics for one document version."""

    total: int = Field(ge=0)
    total_chars: int = Field(ge=0)
    average_chars: int = Field(ge=0)
    min_chars: int = Field(ge=0)
    max_chars: int = Field(ge=0)
    page_start: int | None = None
    page_end: int | None = None


class ChunkPage(BaseModel):
    items: list[ChunkRead]
    total: int = Field(ge=0)
    limit: int
    offset: int
    summary: ChunkSummary | None = None


class WebCaptureDocument(BaseModel):
    filename: str
    heading: str
    status: int | None = None
    bytes: int | None = None
    document_id: uuid.UUID | None = None
    document_status: DocumentStatus | None = None


class WebCaptureSummary(BaseModel):
    available: bool
    base: str | None = None
    fetched_at: datetime | None = None
    page_count: int = Field(default=0, ge=0)
    document_count: int = Field(default=0, ge=0)
    documents: list[WebCaptureDocument] = Field(default_factory=list)


class WebIngestRequest(BaseModel):
    kb_id: uuid.UUID


class WebIngestResult(BaseModel):
    pages_queued: int = Field(ge=0)
    documents_queued: int = Field(ge=0)
    updated: int = Field(default=0, ge=0)
    skipped: int = Field(ge=0)


class DocumentVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_no: int = Field(ge=1)
    status: DocumentStatus
    sha256: str
    text_sha256: str | None = None
    page_count: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime


class ProcessingJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_id: uuid.UUID
    step: JobStep
    status: JobStatus
    attempt: int = Field(ge=1)
    error_code: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


class PageExtractionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    page_no: int = Field(ge=1)
    page_class: PageClass = Field(alias="class")
    method: str
    char_count: int | None = None
    ocr_engine: str | None = None
    ocr_version: str | None = None


class DocumentProvenance(BaseModel):
    """Where an immutable original came from and how it is identified."""

    kind: Literal["web", "upload"]
    source_url: str | None = None
    original_filename: str
    sha256: str | None = None
    discovered_at: datetime


class DocumentDetail(BaseModel):
    document: DocumentRead
    provenance: DocumentProvenance
    versions: list[DocumentVersionRead]
    jobs: list[ProcessingJobRead]
    page_extractions: list[PageExtractionRead]


class OcrAttentionItem(BaseModel):
    document_id: uuid.UUID
    document_title: str
    version_id: uuid.UUID
    version_no: int = Field(ge=1)
    document_status: DocumentStatus
    version_status: DocumentStatus
    page_count: int | None = None
    ocr_pages: int = Field(ge=0)
    page_numbers: list[int] = Field(default_factory=list)
    source_url: str | None = None
    created_at: datetime


class OcrAttentionPage(BaseModel):
    items: list[OcrAttentionItem]
    total: int = Field(ge=0)
    limit: int
    offset: int


class FailedJobItem(BaseModel):
    job_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    version_id: uuid.UUID
    version_no: int = Field(ge=1)
    step: JobStep
    attempt: int = Field(ge=1)
    error_code: str | None = None
    error_message: str | None = None
    finished_at: datetime | None = None
    source_url: str | None = None


class FailedJobPage(BaseModel):
    items: list[FailedJobItem]
    total: int = Field(ge=0)
    limit: int
    offset: int


class InboxScanResult(BaseModel):
    enqueued: int = Field(ge=0)
    rejected: int = Field(default=0, ge=0)
