from __future__ import annotations

import uuid
from datetime import datetime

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


class WebCaptureDocument(BaseModel):
    filename: str
    heading: str
    status: int
    bytes: int | None = None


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


class DocumentDetail(BaseModel):
    document: DocumentRead
    versions: list[DocumentVersionRead]
    jobs: list[ProcessingJobRead]
    page_extractions: list[PageExtractionRead]


class InboxScanResult(BaseModel):
    enqueued: int = Field(ge=0)
