"""FAISS vector database memory backend adapter."""

from __future__ import annotations

from typing import Any

import numpy as np

from sentinelmem.backends.base import BackendWriteError, BaseMemoryBackend, EmbeddingFn, SearchResult
from sentinelmem.embeddings import Embedder
from sentinelmem.models import MemoryRecord


class FAISSBackend(BaseMemoryBackend):
    """FAISS IndexFlat backend; embedding providers are injected and normalized."""

    def __init__(
        self,
        embedding_dimension: int | None = None,
        embedding_fn: EmbeddingFn | None = None,
        index_type: str = "FlatIP",
        *,
        embedder: Embedder | None = None,
        audit_ledger: Any | None = None,
    ) -> None:
        super().__init__(embedding_dimension, embedding_fn, embedder=embedder, audit_ledger=audit_ledger)
        self.index_type = index_type
        self._records: list[MemoryRecord] = []
        self._index: Any = None
        self._init_index()

    def _init_index(self) -> None:
        try:
            import faiss
        except ImportError as error:
            raise RuntimeError("faiss-cpu is required to use FAISSBackend; install project dependencies.") from error
        if self.index_type == "FlatIP":
            self._index = faiss.IndexFlatIP(self.embedding_dimension)
        elif self.index_type == "FlatL2":
            self._index = faiss.IndexFlatL2(self.embedding_dimension)
        else:
            raise ValueError(f"Unsupported FAISS index_type: {self.index_type}")

    @property
    def name(self) -> str:
        return "faiss"

    def _write_records(self, records: list[MemoryRecord]) -> list[str]:
        if not records:
            return []
        try:
            vectors = np.vstack([self.embedding_fn(record.text, self.embedding_dimension) for record in records]).astype(np.float32)
            if vectors.shape != (len(records), self.embedding_dimension):
                raise ValueError(f"Embedding shape {vectors.shape} does not match FAISS index dimension {self.embedding_dimension}")
            if self.index_type == "FlatIP":
                vectors = self._normalize(vectors)
        except Exception as exc:
            raise BackendWriteError(str(exc), mutation_state="none") from exc
        self._index.add(vectors)
        self._records.extend(records)
        return [record.record_id for record in records]

    @staticmethod
    def _normalize(vectors: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        if not np.isfinite(vectors).all() or np.any(norms == 0):
            raise ValueError("FlatIP embeddings must be finite and non-zero")
        # Avoid changing already-normalized float32 embeddings. Re-normalizing
        # them can introduce a second rounding step and shift saved scores.
        if np.all(np.abs(norms - 1.0) <= 1e-6):
            return vectors
        return vectors / norms

    def search(self, query: str, top_k: int = 3) -> list[SearchResult]:
        if top_k <= 0:
            raise ValueError("top_k must be a positive integer")
        if not self._records:
            return []
        query_vector = self.embedding_fn(query, self.embedding_dimension).reshape(1, -1).astype(np.float32)
        if query_vector.shape != (1, self.embedding_dimension):
            raise ValueError(f"Embedding shape {query_vector.shape} does not match FAISS index dimension {self.embedding_dimension}")
        if self.index_type == "FlatIP":
            query_vector = self._normalize(query_vector)
        scores, indices = self._index.search(query_vector, min(top_k, len(self._records)))
        results = []
        for position, score in zip(indices[0], scores[0]):
            if 0 <= position < len(self._records):
                record = self._records[int(position)]
                results.append(SearchResult(
                    record.record_id, record.text, record.provenance, round(float(score), 8), record.metadata
                ))
        return results

    def delete(self, record_id: str) -> bool:
        old_count = len(self._records)
        self._records = [record for record in self._records if record.record_id != record_id]
        if len(self._records) == old_count:
            return False
        self._init_index()
        if self._records:
            vectors = np.vstack([self.embedding_fn(record.text, self.embedding_dimension) for record in self._records]).astype(np.float32)
            self._index.add(vectors)
        return True

    def list(self) -> list[MemoryRecord]:
        return list(self._records)

    def count(self) -> int:
        return len(self._records)

    def clear(self) -> None:
        self._records = []
        self._init_index()
