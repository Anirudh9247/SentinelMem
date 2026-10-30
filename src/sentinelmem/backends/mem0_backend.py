"""Adapter for a configured Mem0 OSS ``Memory`` instance.

Mem0's OSS package is optional. Pass a configured Memory instance to avoid
making model, embedding, and vector-store provider choices in this package.
Writes use ``infer=False`` so this adapter stores the supplied record as-is.
"""

from __future__ import annotations

from typing import Any

from sentinelmem.backends.base import BaseMemoryBackend, SearchResult
from sentinelmem.models import MemoryRecord


class Mem0Backend(BaseMemoryBackend):
    """Normalize a scoped Mem0 OSS store to SentinelMem's backend contract."""

    def __init__(
        self,
        memory: Any | None = None,
        *,
        embedding_dimension: int | None = None,
        user_id: str | None = None,
        agent_id: str | None = None,
        run_id: str,
        list_limit: int = 1000,
        audit_ledger: Any | None = None,
    ) -> None:
        super().__init__(embedding_dimension=embedding_dimension, audit_ledger=audit_ledger)
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("Mem0Backend requires an explicit non-empty run_id scope")
        if not any(value and value.strip() for value in (user_id, agent_id)):
            raise ValueError("Mem0Backend requires an explicit user_id or agent_id scope")
        if list_limit <= 0:
            raise ValueError("list_limit must be positive")
        self.memory = memory if memory is not None else self._create_memory()
        self.scope = {"user_id": user_id, "agent_id": agent_id, "run_id": run_id}
        self.list_limit = list_limit
        self._external_ids: dict[str, str] = {}

    @staticmethod
    def _create_memory() -> Any:
        try:
            from mem0 import Memory
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise ImportError(
                "Mem0 OSS is optional; install sentinelmem[mem0] or pass a configured Memory instance"
            ) from exc
        return Memory()

    @property
    def name(self) -> str:
        return "mem0"

    @staticmethod
    def _results(response: Any) -> list[dict[str, Any]]:
        if isinstance(response, dict):
            rows = response.get("results", [])
            if isinstance(rows, list):
                return [row for row in rows if isinstance(row, dict)]
        if isinstance(response, list):
            return [row for row in response if isinstance(row, dict)]
        return []

    @staticmethod
    def _record_from_item(item: dict[str, Any]) -> MemoryRecord:
        metadata = item.get("metadata") or {}
        sentinel = metadata.get("sentinelmem") or {}
        text = item.get("memory", item.get("text", ""))
        return MemoryRecord(
            record_id=str(sentinel.get("record_id") or item.get("id") or ""),
            text=str(text),
            provenance=str(sentinel.get("provenance", "mem0")),
            timestamp=float(sentinel.get("timestamp", 0.0)),
            metadata=dict(sentinel.get("metadata") or {}),
            source=sentinel.get("source"),
            session_id=sentinel.get("session_id"),
            agent_id=sentinel.get("agent_id"),
            written_at=sentinel.get("written_at"),
            content_hash=sentinel.get("content_hash"),
        )

    def _write_records(self, records: list[MemoryRecord]) -> list[str]:
        output: list[str] = []
        for record in records:
            sentinel = {
                "record_id": record.record_id,
                "provenance": record.provenance,
                "timestamp": record.timestamp,
                "metadata": record.metadata,
                "source": record.source,
                "session_id": record.session_id,
                "agent_id": record.agent_id,
                "written_at": record.written_at,
                "content_hash": record.content_hash,
            }
            response = self.memory.add(
                record.text,
                **self.scope,
                metadata={"sentinelmem": sentinel},
                infer=False,
            )
            rows = self._results(response)
            external_id = str(rows[0].get("id", record.record_id)) if rows else record.record_id
            self._external_ids[record.record_id] = external_id
            output.append(record.record_id)
        return output

    def search(self, query: str, top_k: int = 3) -> list[SearchResult]:
        if top_k <= 0:
            return []
        response = self.memory.search(
            query,
            filters={key: value for key, value in self.scope.items() if value},
            top_k=top_k,
        )
        results: list[SearchResult] = []
        for item in self._results(response)[:top_k]:
            record = self._record_from_item(item)
            external_id = str(item.get("id", record.record_id))
            self._external_ids[record.record_id] = external_id
            results.append(
                SearchResult(
                    record_id=record.record_id,
                    text=record.text,
                    provenance=record.provenance,
                    score=float(item.get("score") or item.get("similarity") or 0.0),
                    metadata={"backend": self.name, **record.metadata},
                )
            )
        return results

    def delete(self, record_id: str) -> bool:
        external_id = self._external_ids.get(record_id)
        if external_id is None:
            external_id = next(
                (
                    str(item.get("id"))
                    for item in self._list_items()
                    if self._record_from_item(item).record_id == record_id and item.get("id")
                ),
                None,
            )
        if external_id is None:
            return False
        self.memory.delete(external_id)
        self._external_ids.pop(record_id, None)
        return True

    def _list_items(self) -> list[dict[str, Any]]:
        response = self.memory.get_all(
            filters={key: value for key, value in self.scope.items() if value},
            top_k=self.list_limit,
        )
        return self._results(response)[: self.list_limit]

    def list(self) -> list[MemoryRecord]:
        return [self._record_from_item(item) for item in self._list_items()]

    def count(self) -> int:
        return len(self._list_items())

    def clear(self) -> None:
        scope = {key: value for key, value in self.scope.items() if value}
        if not scope.get("run_id"):
            raise ValueError("Mem0 clear requires a non-empty run_id to avoid deleting shared data")
        self.memory.delete_all(**scope)
        self._external_ids.clear()
