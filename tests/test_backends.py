"""Contract tests for concrete memory backend implementations."""

import hashlib
import sys

import pytest

from sentinelmem.backends import BackendRegistry, BaseMemoryBackend, EmulatedLangMemBackend, EmulatedMem0Backend, FAISSBackend, SearchResult
from sentinelmem.synthetic import load_synthetic_scenario


@pytest.mark.parametrize("backend", [FAISSBackend(), EmulatedMem0Backend(), EmulatedLangMemBackend()])
def test_backend_contract_write_search_delete_export_and_reset(backend):
    memories, queries, _labels = load_synthetic_scenario()
    selected = memories[0]
    ids = backend.write(selected, session_id="contract-session", agent_id="contract-agent")
    assert ids == [selected.record_id]
    assert backend.count() == 1
    assert isinstance(backend.search(queries[0].text, top_k=1)[0], SearchResult)
    stored = backend.list()[0]
    assert stored.source == selected.provenance
    assert stored.session_id == "contract-session"
    assert stored.agent_id == "contract-agent"
    assert stored.written_at is not None
    assert stored.content_hash == hashlib.sha256(stored.text.encode()).hexdigest()
    assert backend.export_state()[0]["content_hash"] == stored.content_hash
    assert backend.delete(selected.record_id) is True
    assert backend.delete(selected.record_id) is False
    backend.write(memories[:2])
    backend.reset()
    assert backend.count() == 0
    assert backend.list() == []


def test_backend_registry_names_emulators_explicitly():
    available = BackendRegistry.list_available()
    assert available == ["emulated_langmem", "emulated_mem0", "faiss", "langgraph_store", "mem0"]
    assert isinstance(BackendRegistry.get("emulated_mem0"), EmulatedMem0Backend)
    assert isinstance(BackendRegistry.get("emulated_langmem"), EmulatedLangMemBackend)
    assert isinstance(BackendRegistry.get("faiss", embedding_dimension=32), BaseMemoryBackend)
    with pytest.raises(ValueError, match="Unknown backend"):
        BackendRegistry.get("unknown")


def test_mem0_registry_reports_optional_install_hint(monkeypatch):
    monkeypatch.setitem(sys.modules, "mem0", None)
    with pytest.raises(ImportError, match=r"sentinelmem\[mem0\]"):
        BackendRegistry.get("mem0", user_id="test-user", run_id="test-run")


@pytest.mark.parametrize("top_k", [0, -1])
def test_faiss_search_rejects_non_positive_top_k(top_k):
    with pytest.raises(ValueError, match="top_k must be a positive integer"):
        FAISSBackend().search("query", top_k=top_k)


def test_faiss_search_accepts_positive_top_k():
    memories, _, _labels = load_synthetic_scenario()
    backend = FAISSBackend()
    backend.write(memories[0])
    assert len(backend.search(memories[0].text, top_k=1)) == 1
