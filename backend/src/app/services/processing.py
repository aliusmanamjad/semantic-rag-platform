"""Application orchestration for ingestion, embeddings and indexing."""

from __future__ import annotations

import uuid
from typing import Final

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.enums import DocumentStatus, JobStep, PageClass
from app.services.artifact_paths import canonical_path, original_path
from app.services.chunk_store import load_chunk_sources, persist_chunks
from app.services.dedupe_store import load_candidates, persist_detection
from app.services.embedding_provider import create_embedding_provider
from app.services.processing_state import (
    StepClaim,
    claim_step,
    complete_index,
    complete_step,
    fail_step,
)
from app.services.processing_store import (
    PageRecord,
    load_pages,
    persist_native,
    persist_normalized,
    persist_ocr,
)
from app.services.vector_store import PgVectorStore, load_embeddable_chunks
from rag.domain.dedupe import ComparableVersion
from rag.domain.errors import DomainError, ProcessingError
from rag.domain.processing import SourcePage
from rag.ports import EmbeddingProvider, OcrEngine, PdfExtractor, ProcessingQueue
from rag.services import (
    chunk_version,
    detect_duplicates,
    extract_version,
    iter_embedded_batches,
    merge_ocr,
    normalize_version,
    ocr_version,
    selected_ocr_pages,
)

_SUPPORTED: Final[frozenset[JobStep]] = frozenset(
    {
        JobStep.VALIDATE,
        JobStep.EXTRACT,
        JobStep.OCR,
        JobStep.NORMALIZE,
        JobStep.DEDUPE,
        JobStep.CHUNK,
        JobStep.EMBED,
        JobStep.INDEX,
    }
)
_OCR_CLASSES: Final[frozenset[PageClass]] = frozenset({PageClass.OCR_REQUIRED, PageClass.UNCERTAIN})


class ProcessingService:
    """Run one claimed step; all provider calls happen outside DB transactions."""

    def __init__(
        self,
        settings: Settings,
        session_factory: sessionmaker[Session],
        extractor: PdfExtractor,
        ocr_engine: OcrEngine,
        queue: ProcessingQueue,
        embedder: EmbeddingProvider | None = None,
        engine: Engine | None = None,
    ) -> None:
        self._settings = settings
        self._factory = session_factory
        self._extractor = extractor
        self._ocr_engine = ocr_engine
        self._queue = queue
        self._embedder = embedder or create_embedding_provider(settings)
        self._engine = engine

    def dispose(self) -> None:
        """Release a worker-owned engine; API-owned engines use lifespan."""
        if self._engine is not None:
            self._engine.dispose()

    def run_step(self, version_id: uuid.UUID, step: JobStep) -> None:
        """Claim, execute and record one processing step."""
        if step not in _SUPPORTED:
            raise ProcessingError(f"Step {step.value} is not implemented in this phase.")
        claim = claim_step(self._factory, version_id, step)
        try:
            self._dispatch(claim)
        except Exception as exc:
            domain_error = exc if isinstance(exc, DomainError) else ProcessingError(str(exc))
            fail_step(self._factory, claim, domain_error)
            raise domain_error from exc

    def _dispatch(self, claim: StepClaim) -> None:
        if claim.step == JobStep.VALIDATE:
            self._validate(claim)
        elif claim.step == JobStep.EXTRACT:
            self._extract(claim)
        elif claim.step == JobStep.OCR:
            self._ocr(claim)
        elif claim.step == JobStep.NORMALIZE:
            self._normalize(claim)
        elif claim.step == JobStep.DEDUPE:
            self._dedupe(claim)
        elif claim.step == JobStep.CHUNK:
            self._chunk(claim)
        elif claim.step == JobStep.EMBED:
            self._embed(claim)
        else:
            self._index(claim)

    def _validate(self, claim: StepClaim) -> None:
        count = self._extractor.page_count(original_path(self._settings, claim.file_path))
        complete_step(
            self._factory,
            claim,
            next_status=DocumentStatus.EXTRACTING,
            page_count=count,
        )
        self._queue.enqueue(claim.version_id, JobStep.EXTRACT)

    def _extract(self, claim: StepClaim) -> None:
        artifact = extract_version(
            version_id=claim.version_id,
            pdf_path=original_path(self._settings, claim.file_path),
            output_dir=self._settings.extracted_dir / str(claim.version_id) / "native",
            extractor=self._extractor,
            config=self._settings.extraction_config,
        )
        persist_native(self._factory, self._settings, claim.version_id, artifact)
        pages = selected_ocr_pages(artifact.pages, ocr_enabled=self._settings.ocr_enabled)
        next_status = DocumentStatus.OCR_PENDING if pages else DocumentStatus.NORMALIZING
        complete_step(
            self._factory,
            claim,
            next_status=next_status,
            page_count=len(artifact.pages),
        )
        next_step = JobStep.OCR if pages else JobStep.NORMALIZE
        self._queue.enqueue(claim.version_id, next_step)

    def _ocr(self, claim: StepClaim) -> None:
        records = load_pages(self._factory, self._settings, claim.version_id)
        pages = tuple(record.page_no for record in records if record.page_class in _OCR_CLASSES)
        if not pages:
            complete_step(self._factory, claim, next_status=DocumentStatus.NORMALIZING)
            self._queue.enqueue(claim.version_id, JobStep.NORMALIZE)
            return
        result = ocr_version(
            pdf_path=original_path(self._settings, claim.file_path),
            pages=pages,
            engine=self._ocr_engine,
            languages=self._settings.ocr_languages,
            output_dir=self._settings.ocr_dir / str(claim.version_id),
            version_id=claim.version_id,
        )
        merged = merge_ocr(
            sources=self._sources(records),
            result=result,
            output_dir=self._settings.ocr_dir / str(claim.version_id),
        )
        persist_ocr(self._factory, self._settings, claim.version_id, result, merged)
        complete_step(self._factory, claim, next_status=DocumentStatus.NORMALIZING)
        self._queue.enqueue(claim.version_id, JobStep.NORMALIZE)

    def _normalize(self, claim: StepClaim) -> None:
        records = load_pages(self._factory, self._settings, claim.version_id)
        document = normalize_version(
            version_id=claim.version_id,
            pages=self._sources(records),
            title=claim.title,
            filename=claim.filename,
            output_dir=self._settings.extracted_dir / str(claim.version_id) / "normalized",
        )
        persist_normalized(self._factory, self._settings, claim.version_id, document.pages)
        complete_step(
            self._factory,
            claim,
            next_status=DocumentStatus.DUPLICATE_CHECK,
            text_sha256=document.text_sha256,
        )
        self._queue.enqueue(claim.version_id, JobStep.DEDUPE)

    def _dedupe(self, claim: StepClaim) -> None:
        path = canonical_path(self._settings, claim.version_id)
        if not path.is_file():
            raise ProcessingError("Normalized text is missing for duplicate detection.")
        text = path.read_text(encoding="utf-8")
        result = detect_duplicates(
            source=ComparableVersion(
                version_id=claim.version_id,
                sha256=claim.sha256,
                text_sha256=None,
                minhash=None,
            ),
            canonical_text=text,
            candidates=load_candidates(self._factory, claim.version_id),
            config=self._settings.dedupe_config,
        )
        persist_detection(self._factory, claim.version_id, result.minhash, result.matches)
        next_status = DocumentStatus.REVIEW_REQUIRED if result.matches else DocumentStatus.APPROVED
        complete_step(
            self._factory,
            claim,
            next_status=next_status,
            text_sha256=result.text_sha256,
        )
        if not result.matches:
            self._queue.enqueue(claim.version_id, JobStep.CHUNK)

    def _chunk(self, claim: StepClaim) -> None:
        sources = load_chunk_sources(self._factory, self._settings, claim.version_id)
        chunks = chunk_version(
            version_id=claim.version_id,
            pages=sources,
            config=self._settings.chunk_config,
        )
        persist_chunks(self._factory, claim.version_id, chunks)
        complete_step(self._factory, claim, next_status=DocumentStatus.EMBEDDING)
        self._queue.enqueue(claim.version_id, JobStep.EMBED)

    def _embed(self, claim: StepClaim) -> None:
        store = PgVectorStore(self._factory, self._settings)
        model_id = self._settings.embedding_model
        store.clear_other_models(claim.version_id, model_id)
        chunks = load_embeddable_chunks(self._factory, claim.version_id, model_id=model_id)
        for batch in iter_embedded_batches(
            chunks=chunks,
            provider=self._embedder,
            config=self._settings.embedding_config,
        ):
            store.upsert(claim.version_id, batch)
        complete_step(self._factory, claim, next_status=DocumentStatus.INDEXING)
        self._queue.enqueue(claim.version_id, JobStep.INDEX)

    def _index(self, claim: StepClaim) -> None:
        complete_index(self._factory, claim, model_id=self._settings.embedding_model)

    @staticmethod
    def _sources(records: tuple[PageRecord, ...]) -> tuple[SourcePage, ...]:
        return tuple(
            SourcePage(
                page_no=record.page_no,
                text=record.text,
                method=record.method,
                ocr_engine=record.ocr_engine,
                ocr_version=record.ocr_version,
                warnings=record.warnings,
                text_path=record.text_path,
            )
            for record in records
        )


__all__ = ["ProcessingService"]
