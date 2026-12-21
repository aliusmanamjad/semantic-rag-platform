"""Public facade of the framework-free RAG engine. `app` imports only this package."""

from rag.services.answer import (
    build_answer,
    create_answer_service,
    rewrite_followup,
    stream_answer,
)
from rag.services.chunking import chunk_version
from rag.services.dedupe import detect_duplicates
from rag.services.embedding import embed_document_chunks, iter_embedded_batches
from rag.services.ingestion import ValidatedUpload, validate_upload
from rag.services.processing import (
    ExtractionArtifact,
    extract_version,
    merge_ocr,
    normalize_version,
    normalized_sources,
    ocr_version,
    selected_ocr_pages,
)
from rag.services.retrieval import fuse_retrieval_channels, rank_retrieval_candidates

__all__ = [
    "ExtractionArtifact",
    "ValidatedUpload",
    "build_answer",
    "chunk_version",
    "create_answer_service",
    "detect_duplicates",
    "embed_document_chunks",
    "extract_version",
    "fuse_retrieval_channels",
    "iter_embedded_batches",
    "merge_ocr",
    "normalize_version",
    "normalized_sources",
    "ocr_version",
    "rank_retrieval_candidates",
    "rewrite_followup",
    "selected_ocr_pages",
    "stream_answer",
    "validate_upload",
]
