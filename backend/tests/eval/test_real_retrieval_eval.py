"""Opt-in real-corpus retrieval calibration for the X1-AC4 no-evidence gate.

The harness replays extraction -> normalization -> chunking -> embedding in
memory against a local copy of the real PDF and the real embedding model. It
never opens a database connection, so it cannot damage a development or
evidence database (D-070).

Run it explicitly:

    REAL_RETRIEVAL_EVAL=1 uv run --group dev pytest tests/eval/test_real_retrieval_eval.py -q -s

Set REAL_RETRIEVAL_REPORT to override where the JSON report is written.
"""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from app.core.config import Settings, get_settings
from app.services.embedding_provider import create_embedding_provider
from rag.domain.chunking import Chunk, ChunkSource
from rag.domain.embedding import EmbeddableChunk
from rag.extraction import PyMuPdfExtractor
from rag.services import (
    chunk_version,
    extract_version,
    iter_embedded_batches,
    normalize_version,
    normalized_sources,
    selected_ocr_pages,
)

pytestmark = [
    pytest.mark.eval,
    pytest.mark.skipif(
        os.environ.get("REAL_RETRIEVAL_EVAL") != "1",
        reason="opt-in real-corpus eval; set REAL_RETRIEVAL_EVAL=1",
    ),
]

_BACKEND = Path(__file__).resolve().parents[2]
_CASES = Path(__file__).with_name("real_retrieval_cases.json")
_CACHE_DIR = _BACKEND / ".eval" / "cache"
_REPORT_DIR = _BACKEND / ".eval" / "reports"
_SWEEP = tuple(round(0.40 + 0.005 * index, 3) for index in range(111))  # 0.40 .. 0.95
_CACHE_SCHEMA = "v1"


def _load_cases() -> dict[str, Any]:
    return json.loads(_CASES.read_text(encoding="utf-8"))


def _pdf_path(payload: dict[str, Any], settings: Settings) -> Path:
    filename = str(payload["document"]["filename"])
    override = os.environ.get("REAL_RETRIEVAL_PDF")
    if override:
        return Path(override)
    # Relative settings paths resolve against the repository root, while the
    # local document store lives under backend/data; try both locations.
    for candidate in (
        settings.inbox_dir / filename,
        _BACKEND / "data" / "documents" / "inbox" / filename,
        _BACKEND / "data" / "documents" / filename,
    ):
        if candidate.is_file():
            return candidate
    return settings.inbox_dir / filename


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _build_chunks(settings: Settings, pdf_path: Path, workdir: Path) -> tuple[Chunk, ...]:
    version_id = uuid.uuid4()
    extractor = PyMuPdfExtractor()
    artifact = extract_version(
        version_id=version_id,
        pdf_path=pdf_path,
        output_dir=workdir / "native",
        extractor=extractor,
        config=settings.extraction_config,
    )
    ocr_pages = selected_ocr_pages(artifact.pages, ocr_enabled=settings.ocr_enabled)
    assert not ocr_pages, f"real eval expects a digital PDF; pages needing OCR: {ocr_pages}"
    document = normalize_version(
        version_id=version_id,
        pages=normalized_sources(artifact.pages, artifact.text_paths),
        title="LDA Building and Zoning Regulations 2019",
        filename=pdf_path.name,
        output_dir=workdir / "normalized",
    )
    pages = tuple(ChunkSource(page_no=page.page_no, text=page.text) for page in document.pages)
    return chunk_version(version_id=version_id, pages=pages, config=settings.chunk_config)


def _chunk_id(seq: int) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"real-retrieval-eval-chunk-{seq}")


def _cache_key(pdf_sha256: str, settings: Settings) -> str:
    material = "|".join(
        [
            _CACHE_SCHEMA,
            pdf_sha256,
            settings.embedding_model,
            str(settings.embedding_dim),
            str(settings.chunk_size_chars),
            str(settings.chunk_overlap_chars),
            settings.chunk_separators,
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:24]


def _chunk_matrix(settings: Settings, chunks: tuple[Chunk, ...], key: str) -> np.ndarray:
    cache = _CACHE_DIR / f"{key}.npy"
    if cache.is_file():
        matrix = np.load(cache, allow_pickle=False)
        if matrix.shape[0] == len(chunks):
            return matrix
    provider = create_embedding_provider(settings)
    rows = [
        vector
        for batch in iter_embedded_batches(
            chunks=tuple(
                EmbeddableChunk(chunk_id=_chunk_id(chunk.seq), text=chunk.text) for chunk in chunks
            ),
            provider=provider,
            config=settings.embedding_config,
        )
        for vector in batch
    ]
    matrix = np.asarray([row.vector for row in rows], dtype=np.float32)
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    np.save(cache, matrix)
    return matrix


def _ranked(
    matrix: np.ndarray, query_vector: tuple[float, ...], top_k: int
) -> list[tuple[int, float]]:
    scores = matrix @ np.asarray(query_vector, dtype=np.float32)
    order = np.argsort(-scores, kind="stable")[:top_k]
    return [(int(index), float(scores[index])) for index in order]


def _relevant(chunk: Chunk, expected_pages: list[int]) -> bool:
    return any(chunk.page_start <= page <= chunk.page_end for page in expected_pages)


def _report(
    payload: dict[str, Any],
    settings: Settings,
    chunks: tuple[Chunk, ...],
    results: list[dict[str, Any]],
    pdf_sha256: str,
) -> dict[str, Any]:
    answerable = [item for item in results if item["kind"] == "answerable"]
    no_evidence = [item for item in results if item["kind"] == "no_evidence"]
    diagnostics = [item for item in results if item["kind"] == "diagnostic"]
    configured = settings.retrieval_min_score
    top_k = settings.retrieval_top_k
    for item in answerable:
        relevant_scores = [
            score
            for index, score in item["ranked"]
            if _relevant(chunks[index], item["expected_pages"])
        ]
        item["max_relevant_score"] = max(relevant_scores, default=None)
        raw_positions = [
            position
            for position, (index, _score) in enumerate(item["ranked"], start=1)
            if _relevant(chunks[index], item["expected_pages"])
        ]
        item["hit_at_k_raw"] = bool(raw_positions)
        kept = [(index, score) for index, score in item["ranked"] if score >= configured]
        positions = [
            position
            for position, (index, _score) in enumerate(kept, start=1)
            if _relevant(chunks[index], item["expected_pages"])
        ]
        item["rank_at_threshold"] = min(positions) if positions else None
        item["hit_at_k"] = bool(positions)
        item["retained"] = not raw_positions or bool(positions)
        item["reciprocal_rank"] = 1 / min(positions) if positions else 0.0
    for item in no_evidence:
        item["max_score"] = max((score for _index, score in item["ranked"]), default=0.0)
        item["rejected_at_threshold"] = all(score < configured for _index, score in item["ranked"])
    answerable_hits = sum(1 for item in answerable if item["hit_at_k_raw"])
    misses = [item["id"] for item in answerable if not item["hit_at_k_raw"]]
    no_evidence_max = max((item["max_score"] for item in no_evidence), default=0.0)
    relevant_scores = [
        item["max_relevant_score"] for item in answerable if item["max_relevant_score"] is not None
    ]
    answerable_min = min(relevant_scores, default=None)
    feasible = [
        threshold
        for threshold in _SWEEP
        if threshold > no_evidence_max and all(threshold <= score for score in relevant_scores)
    ]
    recommended = None
    if answerable_min is not None and answerable_min > no_evidence_max:
        midpoint = (no_evidence_max + answerable_min) / 2
        recommended = round(midpoint * 100) / 100
        if not (no_evidence_max < recommended <= answerable_min):
            recommended = round(midpoint, 3)
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "document": {
            "filename": payload["document"]["filename"],
            "sha256": pdf_sha256,
            "pages": payload["document"]["page_count"],
        },
        "config": {
            "embedding_model": settings.embedding_model,
            "embedding_dim": settings.embedding_dim,
            "embedding_device": settings.embedding_device,
            "chunk_size_chars": settings.chunk_size_chars,
            "chunk_overlap_chars": settings.chunk_overlap_chars,
            "top_k": top_k,
            "ef_search": settings.hnsw_ef_search,
            "configured_min_score": configured,
        },
        "corpus": {"chunks": len(chunks)},
        "results": results,
        "summary": {
            "answerable_cases": len(answerable),
            "no_evidence_cases": len(no_evidence),
            "diagnostic_cases": len(diagnostics),
            "hit_at_k": answerable_hits / len(answerable) if answerable else 0.0,
            "answerable_misses": misses,
            "mrr": (
                sum(item["reciprocal_rank"] for item in answerable) / len(answerable)
                if answerable
                else 0.0
            ),
            "no_evidence_max_score": no_evidence_max,
            "answerable_min_relevant_score": answerable_min,
            "separation_band": [no_evidence_max, answerable_min],
            "separation_possible": bool(feasible),
            "feasible_threshold_count": len(feasible),
            "feasible_thresholds": [feasible[0], feasible[-1]] if feasible else [],
            "recommended_min_score": recommended,
            "configured_threshold_passes": bool(
                all(item["rejected_at_threshold"] for item in no_evidence)
                and all(item["retained"] for item in answerable)
            ),
        },
    }


def _write_report(report: dict[str, Any]) -> Path:
    override = os.environ.get("REAL_RETRIEVAL_REPORT")
    if override:
        path = Path(override)
    else:
        stamp = report["generated_at"].replace(":", "").replace("+", "-").replace(".", "-")
        path = _REPORT_DIR / f"real-retrieval-{stamp}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return path


def test_real_corpus_retrieval_calibration(tmp_path: Path) -> None:
    settings = get_settings()
    payload = _load_cases()
    pdf_path = _pdf_path(payload, settings)
    if not pdf_path.is_file():
        pytest.skip(f"real PDF not available at {pdf_path}")
    pdf_sha256 = _file_sha256(pdf_path)
    assert pdf_sha256 == payload["document"]["sha256"], "the real PDF does not match the case set"

    chunks = _build_chunks(settings, pdf_path, tmp_path)
    matrix = _chunk_matrix(settings, chunks, _cache_key(pdf_sha256, settings))
    assert matrix.shape == (len(chunks), settings.embedding_dim)
    provider = create_embedding_provider(settings)

    results: list[dict[str, Any]] = []
    for case in payload["cases"]:
        query_vector = provider.embed_query(case["question"])
        ranked = _ranked(matrix, query_vector, settings.retrieval_top_k)
        results.append(
            {
                "id": case["id"],
                "question": case["question"],
                "kind": case["kind"],
                "expected_pages": case.get("expected_pages", []),
                "ranked": ranked,
                "pages": [chunks[index].page_start for index, _score in ranked],
                "scores": [round(score, 4) for _index, score in ranked],
            }
        )

    report = _report(payload, settings, chunks, results, pdf_sha256)
    path = _write_report(report)
    summary = report["summary"]
    assert summary["separation_possible"], (
        f"no single min_score separates no-evidence from answerable cases: "
        f"band={summary['separation_band']}; report={path}"
    )
    assert summary["configured_threshold_passes"], (
        f"RETRIEVAL_MIN_SCORE={report['config']['configured_min_score']} fails the real cases; "
        f"recommended={summary['recommended_min_score']}; report={path}"
    )
