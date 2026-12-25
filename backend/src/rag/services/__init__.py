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
from rag.services.retrieval import (
    adapt_retrieval_config,
    collapse_duplicate_chunks,
    expand_query_text,
    fuse_retrieval_channels,
    fuse_retrieval_lists,
    rank_retrieval_candidates,
    split_query_variants,
    trim_question_for_embedding,
)

__all__ = [
    "ExtractionArtifact",
    "ValidatedUpload",
    "adapt_retrieval_config",
    "build_answer",
    "chunk_version",
    "collapse_duplicate_chunks",
    "create_answer_service",
    "detect_duplicates",
    "embed_document_chunks",
    "expand_query_text",
    "extract_version",
    "fuse_retrieval_channels",
    "fuse_retrieval_lists",
    "iter_embedded_batches",
    "merge_ocr",
    "normalize_version",
    "normalized_sources",
    "ocr_version",
    "rank_retrieval_candidates",
    "rewrite_followup",
    "selected_ocr_pages",
    "split_query_variants",
    "stream_answer",
    "trim_question_for_embedding",
    "validate_upload",
]
