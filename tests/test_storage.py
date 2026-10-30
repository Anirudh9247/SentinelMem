"""SQLite provenance and persistence tests."""

import sqlite3

import pytest

from sentinelmem.backends import FAISSBackend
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
    record = MemoryRecord("m-quarantine", "Synthetic suspicious placeholder", label="instruction_shaped")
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
