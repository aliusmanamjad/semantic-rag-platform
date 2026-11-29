"""Framework-free embedding orchestration."""

from rag.embeddings.service import embed_chunks, iter_embedded_batches

__all__ = ["embed_chunks", "iter_embedded_batches"]
