"""SQLite provenance and persistence tests."""

import sqlite3

import pytest

from sentinelmem.backends import BackendWriteError, FAISSBackend
from sentinelmem.models import MemoryRecord
from sentinelmem.storage import SQLiteLedger


def test_write_provenance_and_audit_survive_reopen(tmp_path):
    database = tmp_path / "research.sqlite3"
    ledger = SQLiteLedger(database)
    backend = FAISSBackend(embedding_dimension=64, audit_ledger=ledger)
    record = MemoryRecord("m-restart", "Synthetic local record", provenance="untrusted_import")
    backend.write(record, session_id="session-7", agent_id="agent-a")

    reopened = SQLiteLedger(database)
    provenance = reopened.get_provenance("m-restart")
    assert provenance is not None
    assert provenance["source"] == "untrusted_import"
    assert provenance["session_id"] == "session-7"
    assert provenance["agent_id"] == "agent-a"
    assert len(provenance["content_hash"]) == 64
    assert [event["event_type"] for event in reopened.list_audit_events()] == [
        "memory_write_intent",
        "memory_written",
        "memory_write_committed",
    ]
    assert reopened.list_write_intents()[0]["status"] == "committed"
    assert reopened.verify_audit_chain()


def test_quarantine_survives_reopen(tmp_path):
    database = tmp_path / "quarantine.sqlite3"
    record = MemoryRecord("m-quarantine", "Synthetic suspicious placeholder")
    SQLiteLedger(database).quarantine_record(record, "fixture review", 0.25)

    reopened_items = SQLiteLedger(database).list_quarantine()
    assert len(reopened_items) == 1
    assert reopened_items[0]["record"]["record_id"] == record.record_id
    assert reopened_items[0]["reason"] == "fixture review"
    assert reopened_items[0]["status"] == "quarantined"
    assert SQLiteLedger(database).verify_audit_chain()


def test_ledger_intent_failure_prevents_backend_write(tmp_path, monkeypatch):
    ledger = SQLiteLedger(tmp_path / "intent-failure.sqlite3")
    backend = FAISSBackend(audit_ledger=ledger)

    def fail_begin(_records):
        raise sqlite3.OperationalError("injected ledger failure")

    monkeypatch.setattr(ledger, "begin_write", fail_begin)
    with pytest.raises(sqlite3.OperationalError, match="injected ledger failure"):
        backend.write(MemoryRecord("m-intent-fail", "Synthetic record"))

    assert backend.count() == 0
    assert ledger.list_audit_events() == []


def test_ledger_commit_failure_leaves_explicit_pending_intent(tmp_path, monkeypatch):
    ledger = SQLiteLedger(tmp_path / "commit-failure.sqlite3")
    backend = FAISSBackend(audit_ledger=ledger)

    def fail_commit(_intent_id, _records):
        raise sqlite3.OperationalError("injected ledger failure")

    monkeypatch.setattr(ledger, "commit_write", fail_commit)
    with pytest.raises(RuntimeError, match="audit intent .* remains pending"):
        backend.write(MemoryRecord("m-commit-fail", "Synthetic record"))

    assert backend.count() == 1
    intents = ledger.list_write_intents()
    assert len(intents) == 1
    assert intents[0]["status"] == "pending"
    assert intents[0]["records"][0]["record_id"] == "m-commit-fail"
    assert [event["event_type"] for event in ledger.list_audit_events()] == [
        "memory_write_intent"
    ]
    assert ledger.verify_audit_chain()


def test_backend_failure_is_recorded_for_reconciliation(tmp_path, monkeypatch):
    ledger = SQLiteLedger(tmp_path / "backend-failure.sqlite3")
    backend = FAISSBackend(audit_ledger=ledger)

    def fail_backend(_records):
        raise RuntimeError("injected backend failure")

    monkeypatch.setattr(backend, "_write_records", fail_backend)
    with pytest.raises(RuntimeError, match="injected backend failure"):
        backend.write(MemoryRecord("m-backend-fail", "Synthetic record"))

    assert backend.count() == 0
    assert ledger.list_write_intents()[0]["status"] == "needs_reconciliation"
    assert [event["event_type"] for event in ledger.list_audit_events()] == [
        "memory_write_intent",
        "memory_write_failed",
    ]
    assert ledger.verify_audit_chain()


def test_known_no_write_failure_is_marked_failed_and_excluded_from_unresolved(tmp_path, monkeypatch):
    ledger = SQLiteLedger(tmp_path / "known-no-write.sqlite3")
    backend = FAISSBackend(audit_ledger=ledger)

    def fail_before_mutation(_records):
        raise BackendWriteError("embedding failed before insert", mutation_state="none")

    monkeypatch.setattr(backend, "_write_records", fail_before_mutation)
    with pytest.raises(BackendWriteError, match="before insert"):
        backend.write(MemoryRecord("m-known-fail", "Synthetic record"))

    intents = ledger.list_write_intents()
    assert intents[0]["status"] == "failed"
    assert ledger.list_unresolved_write_intents() == []


def test_partial_write_is_unresolved_and_listing_includes_pending(tmp_path, monkeypatch):
    ledger = SQLiteLedger(tmp_path / "partial-write.sqlite3")
    backend = FAISSBackend(audit_ledger=ledger)
    original_write = backend._write_records

    def write_one_then_fail(records):
        original_write(records[:1])
        raise BackendWriteError("batch stopped after one record", mutation_state="partial")

    monkeypatch.setattr(backend, "_write_records", write_one_then_fail)
    with pytest.raises(BackendWriteError, match="after one record"):
        backend.write([
            MemoryRecord("m-partial-1", "First record"),
            MemoryRecord("m-partial-2", "Second record"),
        ])

    unresolved = ledger.list_unresolved_write_intents()
    assert len(unresolved) == 1
    assert unresolved[0]["status"] == "needs_reconciliation"

    pending_ledger = SQLiteLedger(tmp_path / "pending-write.sqlite3")
    pending_backend = FAISSBackend(audit_ledger=pending_ledger)
    monkeypatch.setattr(
        pending_ledger,
        "commit_write",
        lambda *_args: (_ for _ in ()).throw(sqlite3.OperationalError("commit failed")),
    )
    with pytest.raises(RuntimeError, match="remains pending"):
        pending_backend.write(MemoryRecord("m-pending", "Pending record"))
    assert [item["status"] for item in pending_ledger.list_unresolved_write_intents()] == ["pending"]
