"""Shared SQL helpers for B4 integration tests."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.enums import DocumentStatus, JobStep, KBAccessLevel
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase
from app.db.models.rag import DuplicateCandidate
from app.services.artifact_paths import canonical_path
from app.services.processing import ProcessingService


def kb_id(app: FastAPI, name: str) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name, access_level=KBAccessLevel.PRIVATE)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def upload(
    app: FastAPI, client: TestClient, fixtures: Path, name: str, knowledge_base: uuid.UUID
) -> tuple[uuid.UUID, uuid.UUID]:
    response = client.post(
        "/api/v1/documents",
        files={"file": (name, (fixtures / name).read_bytes(), "application/pdf")},
        data={"kb_id": str(knowledge_base)},
    )
    assert response.status_code == 202, response.text
    document_id = uuid.UUID(response.json()["id"])
    with app.state.session_factory() as session:
        version_id = session.scalar(
            select(DocumentVersion.id).where(DocumentVersion.document_id == document_id)
        )
    assert version_id is not None
    return document_id, version_id


def process(service: ProcessingService, version_id: uuid.UUID, *, dedupe: bool = True) -> None:
    for step in (JobStep.VALIDATE, JobStep.EXTRACT, JobStep.NORMALIZE):
        service.run_step(version_id, step)
    if dedupe:
        service.run_step(version_id, JobStep.DEDUPE)


def status(
    app: FastAPI, version_id: uuid.UUID
) -> tuple[DocumentStatus, DocumentStatus, str | None]:
    with app.state.session_factory() as session:
        version = session.get(DocumentVersion, version_id)
        assert version is not None
        document = session.get(Document, version.document_id)
        assert document is not None
        return version.status, document.status, version.text_sha256


def candidates(app: FastAPI, source_id: uuid.UUID) -> list[DuplicateCandidate]:
    with app.state.session_factory() as session:
        return list(
            session.scalars(
                select(DuplicateCandidate).where(DuplicateCandidate.source_version_id == source_id)
            )
        )


def sha(app: FastAPI, version_id: uuid.UUID) -> str:
    with app.state.session_factory() as session:
        version = session.get(DocumentVersion, version_id)
        assert version is not None
        return version.sha256


def canonical_text(app: FastAPI, version_id: uuid.UUID) -> str:
    return canonical_path(app.state.settings, version_id).read_text(encoding="utf-8")
