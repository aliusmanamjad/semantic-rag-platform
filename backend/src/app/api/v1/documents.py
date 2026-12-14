from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.api.deps import (
    AccessContext,
    AdminDep,
    ReviewerDep,
    access_context,
    document_service_dependency,
    settings_dependency,
    web_ingest_service_dependency,
)
from app.core.config import Settings
from app.schemas.documents import (
    DocumentDetail,
    DocumentPage,
    DocumentRead,
    DocumentVersionRead,
    InboxScanResult,
    ProcessingJobRead,
    WebCaptureDocument,
    WebCaptureSummary,
    WebIngestRequest,
    WebIngestResult,
)
from app.services.document_actions import DocumentLifecycleService
from app.services.web_corpus import load_manifest
from app.services.web_ingest import WebCorpusIngestor

router = APIRouter(prefix="/documents", tags=["documents"])

ContextDep = Annotated[AccessContext, Depends(access_context)]
ServiceDep = Annotated[DocumentLifecycleService, Depends(document_service_dependency)]
WebIngestDep = Annotated[WebCorpusIngestor, Depends(web_ingest_service_dependency)]
LimitDep = Annotated[int, Query(ge=1, le=100)]


@router.get("", response_model=DocumentPage, summary="List documents")
def list_documents(
    context: ContextDep,
    service: ServiceDep,
    kb_id: uuid.UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    include_archived: Annotated[bool, Query(alias="include_archived")] = False,
    limit: LimitDep = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DocumentPage:
    return service.list_documents(
        context,
        kb_id=kb_id,
        status=status_filter,
        limit=limit,
        offset=offset,
        include_archived=include_archived,
    )


@router.post(
    "", response_model=DocumentRead, status_code=status.HTTP_202_ACCEPTED, summary="Upload PDF"
)
def upload_document(
    file: Annotated[UploadFile, File()],
    kb_id: Annotated[uuid.UUID, Form()],
    admin: AdminDep,
    service: ServiceDep,
) -> DocumentRead:
    return service.upload(
        kb_id=kb_id,
        filename=file.filename or "",
        stream=file.file,
        actor_id=admin.id,
    )


@router.post(
    "/inbox-scan",
    response_model=InboxScanResult,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Scan the inbox",
)
def scan_inbox(admin: AdminDep, service: ServiceDep) -> InboxScanResult:
    return service.scan_inbox(admin.id)


@router.get(
    "/web-captures",
    response_model=WebCaptureSummary,
    summary="Website corpus captures",
)
def web_captures(
    reviewer: ReviewerDep,
    settings: Annotated[Settings, Depends(settings_dependency)],
) -> WebCaptureSummary:
    """Report the locally captured website corpus, if one exists."""
    _ = reviewer
    manifest = load_manifest(settings.documents_dir.parent / "websites")
    if manifest is None:
        return WebCaptureSummary(available=False)
    documents = [
        WebCaptureDocument(
            filename=str(item.get("filename", "")),
            heading=str(item.get("heading", "")),
            status=int(item.get("status") or 0),
            bytes=item.get("bytes"),
        )
        for item in manifest.get("documents", [])
        if isinstance(item, dict)
    ]
    return WebCaptureSummary(
        available=True,
        base=manifest.get("base"),
        fetched_at=manifest.get("fetched_at"),
        page_count=len(manifest.get("pages", [])),
        document_count=len(documents),
        documents=documents,
    )


@router.post(
    "/web-ingest",
    response_model=WebIngestResult,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue website captures as documents",
)
def ingest_web_captures(
    payload: WebIngestRequest,
    admin: AdminDep,
    service: WebIngestDep,
) -> WebIngestResult:
    """Register captured pages and files, then process them like uploads."""
    return service.ingest(payload.kb_id, admin.id)


@router.get("/{doc_id}", response_model=DocumentDetail, summary="Get document detail")
def get_document(doc_id: uuid.UUID, context: ContextDep, service: ServiceDep) -> DocumentDetail:
    return service.detail(context, doc_id)


@router.get("/{doc_id}/versions", response_model=list[DocumentVersionRead], summary="List versions")
def list_versions(
    doc_id: uuid.UUID, context: ContextDep, service: ServiceDep
) -> list[DocumentVersionRead]:
    return service.versions(context, doc_id)


@router.get("/{doc_id}/jobs", response_model=list[ProcessingJobRead], summary="List jobs")
def list_jobs(
    doc_id: uuid.UUID, context: ContextDep, service: ServiceDep
) -> list[ProcessingJobRead]:
    return service.jobs(context, doc_id)


@router.post(
    "/{doc_id}/reprocess",
    response_model=DocumentRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Create a new version",
)
def reprocess_document(
    doc_id: uuid.UUID, reviewer: ReviewerDep, service: ServiceDep
) -> DocumentRead:
    return service.reprocess(doc_id, reviewer.id)


@router.post(
    "/{doc_id}/retry",
    response_model=DocumentRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retry a failed step",
)
def retry_document(doc_id: uuid.UUID, reviewer: ReviewerDep, service: ServiceDep) -> DocumentRead:
    return service.retry(doc_id, reviewer.id)


@router.delete("/{doc_id}", response_model=DocumentRead, summary="Archive a document")
def archive_document(doc_id: uuid.UUID, admin: AdminDep, service: ServiceDep) -> DocumentRead:
    return service.archive(doc_id, admin.id)


@router.post(
    "/{doc_id}/restore", response_model=DocumentRead, summary="Restore an archived document"
)
def restore_document(doc_id: uuid.UUID, admin: AdminDep, service: ServiceDep) -> DocumentRead:
    return service.restore(doc_id, admin.id)
