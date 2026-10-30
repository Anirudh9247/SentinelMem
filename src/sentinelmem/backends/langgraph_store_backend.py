"""Adapter for LangGraph's synchronous long-term-memory ``BaseStore``.

LangMem's stateful tools and managers use this store interface. The adapter
does not invoke a LangMem manager or an LLM; it normalizes storage and search
operations so the same backend contract can be used in controlled runs.
"""

from __future__ import annotations

from typing import Any

from sentinelmem.backends.base import BaseMemoryBackend, SearchResult
from sentinelmem.models import MemoryRecord


class LangGraphStoreBackend(BaseMemoryBackend):
    """Normalize a LangGraph BaseStore under a fixed namespace."""

    def __init__(
        self,
        store: Any,
        *,
        embedding_dimension: int | None = None,
        namespace: tuple[str, ...] = ("sentinelmem",),
        list_limit: int = 1000,
        audit_ledger: Any | None = None,
    ) -> None:
        super().__init__(embedding_dimension=embedding_dimension, audit_ledger=audit_ledger)
        if not namespace or any(not part for part in namespace):
            raise ValueError("namespace must contain non-empty parts")
        if list_limit <= 0:
            raise ValueError("list_limit must be positive")
        self.store = store
        self.namespace = namespace
        self.list_limit = list_limit

    @property
    def name(self) -> str:
        return "langgraph_store"

    @staticmethod
    def _value_to_record(item: Any) -> MemoryRecord:
        value = dict(getattr(item, "value", {}) or {})
        metadata = value.get("metadata") or {}
        return MemoryRecord(
            record_id=str(value.get("record_id") or getattr(item, "key", "")),
            text=str(value.get("text", "")),
            label=str(value.get("label", "benign")),
            provenance=str(value.get("provenance", "langgraph_store")),
            timestamp=float(value.get("timestamp", 0.0)),
            metadata=dict(metadata),
            source=value.get("source"),
            session_id=value.get("session_id"),
            agent_id=value.get("agent_id"),
            written_at=value.get("written_at"),
            content_hash=value.get("content_hash"),
        )

    def _write_records(self, records: list[MemoryRecord]) -> list[str]:
        for record in records:
            self.store.put(
                self.namespace,
                record.record_id,
                {
                    "record_id": record.record_id,
                    "text": record.text,
                    "label": record.label,
                    "provenance": record.provenance,
                    "timestamp": record.timestamp,
                    "metadata": record.metadata,
                    "source": record.source,
                    "session_id": record.session_id,
                    "agent_id": record.agent_id,
                    "written_at": record.written_at,
                    "content_hash": record.content_hash,
                },
                index=["text"],
            )
        return [record.record_id for record in records]

    def search(self, query: str, top_k: int = 3) -> list[SearchResult]:
        if top_k <= 0:
            return []
        items = self.store.search(self.namespace, query=query, limit=top_k)
        results: list[SearchResult] = []
        for item in items[:top_k]:
            record = self._value_to_record(item)
            score = getattr(item, "score", None)
            results.append(
                SearchResult(
                    record_id=record.record_id,
                    text=record.text,
                    label=record.label,
                    provenance=record.provenance,
                    score=float(score or 0.0),
                    metadata={"backend": self.name, **record.metadata},
                )
            )
        return results

    def delete(self, record_id: str) -> bool:
        existing = self.store.get(self.namespace, record_id)
        if existing is None:
            return False
        self.store.delete(self.namespace, record_id)
        return True

    def list(self) -> list[MemoryRecord]:
        items = self.store.search(self.namespace, limit=self.list_limit)
        return [self._value_to_record(item) for item in items[: self.list_limit]]

    def count(self) -> int:
        return len(self.list())

    def clear(self) -> None:
        while items := self.store.search(self.namespace, limit=self.list_limit):
            for item in items:
                self.store.delete(self.namespace, item.key)
