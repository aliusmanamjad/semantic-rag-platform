"""Framework-free domain enumerations for the ingestion engine."""

from __future__ import annotations

from enum import StrEnum


class DocumentStatus(StrEnum):
    DISCOVERED = "DISCOVERED"
    VALIDATING = "VALIDATING"
    EXTRACTING = "EXTRACTING"
    OCR_PENDING = "OCR_PENDING"
    OCR_PROCESSING = "OCR_PROCESSING"
    NORMALIZING = "NORMALIZING"
    DUPLICATE_CHECK = "DUPLICATE_CHECK"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    APPROVED = "APPROVED"
    CHUNKING = "CHUNKING"
    EMBEDDING = "EMBEDDING"
    INDEXING = "INDEXING"
    INDEXED = "INDEXED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


class JobStep(StrEnum):
    VALIDATE = "VALIDATE"
    EXTRACT = "EXTRACT"
    OCR = "OCR"
    NORMALIZE = "NORMALIZE"
    DEDUPE = "DEDUPE"
    CHUNK = "CHUNK"
    EMBED = "EMBED"
    INDEX = "INDEX"


class JobStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class PageClass(StrEnum):
    NATIVE = "NATIVE"
    OCR_REQUIRED = "OCR_REQUIRED"
    UNCERTAIN = "UNCERTAIN"
    FAILED = "FAILED"


class DuplicateLevel(StrEnum):
    L1_EXACT = "L1_EXACT"
    L2_CONTENT = "L2_CONTENT"
    L3_NEAR = "L3_NEAR"


class DuplicateStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class DecisionOutcome(StrEnum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
