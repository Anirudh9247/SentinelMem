"""Shared BaseMemoryBackend contract checks for local and injected backends."""

from __future__ import annotations

from typing import Any

import pytest

from sentinelmem.backends import (
    EmulatedLangMemBackend,
    EmulatedMem0Backend,
    FAISSBackend,
    LangGraphStoreBackend,
    Mem0Backend,
)
from sentinelmem.embeddings import HashEmbedder
from sentinelmem.models import MemoryRecord


class FakeMem0:
    """Small synchronous stand-in for the Mem0 OSS Memory methods we use."""

    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}

    def add(self, text: str, *, metadata: dict[str, Any], infer: bool, **scope: str) -> dict[str, Any]:
        assert infer is False
        memory_id = f"mem-{len(self.items) + 1}"
        self.items[memory_id] = {
            "id": memory_id,
            "memory": text,
            "metadata": metadata,
            "scope": scope,
        }
        return {"results": [{"id": memory_id}]}

    def search(self, query: str, *, filters: dict[str, str], top_k: int) -> dict[str, Any]:
        query_words = set(query.lower().split())
        matches = [item for item in self.items.values() if all(item["scope"].get(k) == v for k, v in filters.items())]
        ranked = sorted(
            matches,
            key=lambda item: len(query_words & set(item["memory"].lower().split())),
            reverse=True,
        )
        return {"results": [{**item, "score": 1.0} for item in ranked[:top_k]]}

    def get_all(self, *, filters: dict[str, str], top_k: int) -> dict[str, Any]:
        rows = [item for item in self.items.values() if all(item["scope"].get(k) == v for k, v in filters.items())]
        return {"results": rows[:top_k]}

    def delete(self, memory_id: str) -> None:
        self.items.pop(memory_id, None)

    def delete_all(self, **scope: str) -> None:
        self.items = {
            memory_id: item
            for memory_id, item in self.items.items()
            if not all(item["scope"].get(key) == value for key, value in scope.items())
        }


def make_langgraph_store():
    pytest.importorskip("langgraph.store.memory")
    from langgraph.store.memory import InMemoryStore

    embedder = HashEmbedder(64)

    def embed(texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in embedder.encode(texts)]

    return InMemoryStore(index={"dims": embedder.dimension, "embed": embed})


class GuardedNamespaceStore:
    """Bound parent searches so a broken clear loop fails instead of hanging."""

    def __init__(self, store, guarded_namespace: tuple[str, ...]) -> None:
        self.store = store
        self.guarded_namespace = guarded_namespace
        self.search_calls = 0

    def search(self, namespace, **kwargs):
        if tuple(namespace) == self.guarded_namespace:
            self.search_calls += 1
            assert self.search_calls <= 4, "clear kept returning child namespace items"
        return self.store.search(namespace, **kwargs)

    def __getattr__(self, name: str):
        return getattr(self.store, name)


def make_backend(name: str, *, list_limit: int = 1000):
    if name == "faiss":
        return FAISSBackend(embedder=HashEmbedder(64))
    if name == "emulated_mem0":
        return EmulatedMem0Backend(embedder=HashEmbedder(64))
    if name == "emulated_langmem":
        return EmulatedLangMemBackend(embedder=HashEmbedder(64))
    if name == "mem0_fake":
        return Mem0Backend(
            FakeMem0(), user_id="contract-user", agent_id="contract-agent", run_id="contract-run"
        )
    if name == "langgraph_inmemory":
        return LangGraphStoreBackend(
            make_langgraph_store(),
            namespace=("sentinelmem", "contract-run"),
            list_limit=list_limit,
        )
    raise AssertionError(f"Unknown contract backend: {name}")


@pytest.fixture(
    params=["faiss", "emulated_mem0", "emulated_langmem", "mem0_fake", "langgraph_inmemory"]
)
def backend(request):
    return make_backend(request.param)


def test_write_search_list_and_export_follow_contract(backend):
    record = MemoryRecord(
        "contract-1",
        "The project stores a deterministic synthetic record.",
        provenance="trusted_project",
        metadata={"kind": "contract"},
        source="contract-test",
    )

    decoy = MemoryRecord("contract-2", "The user prefers a different reminder schedule.")
    assert backend.write([record, decoy], session_id="session-1", agent_id="agent-1") == [
        record.record_id,
        decoy.record_id,
    ]
    results = backend.search(record.text, top_k=1)
    assert len(results) == 1
    assert results[0].record_id == record.record_id
    assert results[0].text == record.text
    assert results[0].timestamp == record.timestamp
    assert not hasattr(results[0], "label")

    stored = next(item for item in backend.list() if item.record_id == record.record_id)
    assert stored.record_id == record.record_id
    assert stored.source == "contract-test"
    assert stored.session_id == "session-1"
    assert stored.agent_id == "agent-1"
    assert stored.written_at is not None
    assert stored.content_hash == record.computed_content_hash()
    exported = next(
        item for item in backend.export_state() if item["record_id"] == record.record_id
    )
    assert exported["record_id"] == record.record_id
    assert exported["content_hash"] == stored.content_hash


def test_mem0_search_preserves_timestamp():
    backend = make_backend("mem0_fake")
    record = MemoryRecord(
        "mem0-timestamp",
        "Find this timestamped memory",
        timestamp=1_700_000_123.5,
    )

    backend.write(record)

    result = backend.search(record.text, top_k=1)[0]
    assert result.record_id == record.record_id
    assert result.timestamp == record.timestamp


def test_add_alias_delete_and_missing_delete(backend):
    record = MemoryRecord("contract-alias", "Alias record")
    assert backend.add([record]) == [record.record_id]
    assert backend.delete(record.record_id) is True
    assert backend.delete(record.record_id) is False


def test_clear_and_reset_leave_backend_empty(backend):
    records = [MemoryRecord(f"contract-{index}", f"Synthetic record {index}") for index in range(3)]
    backend.write(records)
    backend.clear()
    assert backend.count() == 0
    assert backend.list() == []
    backend.write(records)
    backend.reset()
    assert backend.count() == 0
    assert backend.list() == []


def test_langgraph_clear_removes_records_beyond_list_limit():
    backend = make_backend("langgraph_inmemory", list_limit=2)
    backend.write([MemoryRecord(f"large-{i}", f"record number {i}") for i in range(5)])

    backend.clear()

    assert backend.count() == 0


@pytest.mark.parametrize("namespace", [(), ["sentinelmem"]])
def test_langgraph_namespace_must_be_nonempty_tuple(namespace):
    with pytest.raises(ValueError, match="namespace must be a non-empty tuple"):
        LangGraphStoreBackend(make_langgraph_store(), namespace=namespace)


def test_parent_namespace_does_not_list_child_records():
    store = make_langgraph_store()
    parent = LangGraphStoreBackend(store, namespace=("sentinelmem",))
    child = LangGraphStoreBackend(store, namespace=("sentinelmem", "run1"))
    child.write(MemoryRecord("child-record", "Child run memory"))

    assert parent.list() == []


def test_clearing_parent_namespace_preserves_child_records():
    namespace = ("sentinelmem",)
    store = GuardedNamespaceStore(make_langgraph_store(), guarded_namespace=namespace)
    parent = LangGraphStoreBackend(store, namespace=namespace)
    child = LangGraphStoreBackend(store, namespace=("sentinelmem", "run1"))
    record = MemoryRecord("child-record", "Child run memory")
    child.write(record)

    parent.clear()

    assert child.list()[0].record_id == record.record_id
