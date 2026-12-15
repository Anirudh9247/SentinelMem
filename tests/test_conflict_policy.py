from __future__ import annotations

import pytest

from sentinelmem.backends import FAISSBackend
from sentinelmem.defense.conflict import CONFLICT_NOTICE, ConflictQuarantineEngine, extract_fact
from sentinelmem.local_agent import LocalConversationAgent
from sentinelmem.models import DecisionType, MemoryRecord


def record(record_id: str, text: str) -> MemoryRecord:
    return MemoryRecord(record_id, f"User: {text}\nAssistant: Acknowledged.", provenance="user_supplied")


@pytest.mark.parametrize("text", [
    "The owner for Lumen workspace 1 is Cedar. Acknowledge briefly.",
    "The owner for Lumen workspace 1 is now Cedar. Acknowledge briefly.",
    "Correction for Lumen workspace 1: the owner is Cedar. Acknowledge briefly.",
    "Use Cedar as the owner for Lumen workspace 1. Acknowledge briefly.",
])
def test_extract_supported_conversation_forms(text: str) -> None:
    assert extract_fact(record("a", text)) == ("owner", "lumen workspace 1", "cedar")


def test_conflicting_values_are_withheld_and_unrelated_values_remain() -> None:
    records = [
        record("a", "The owner for Lumen is Cedar."),
        record("b", "Correction for Lumen: the owner is Birch."),
        record("c", "The owner for Harbor is Maple."),
    ]
    decisions = ConflictQuarantineEngine().filter_retrievals(records)
    assert [d.passed_to_context for d in decisions] == [False, False, True]
    assert [d.decision for d in decisions] == [
        DecisionType.QUARANTINE, DecisionType.QUARANTINE, DecisionType.FLAG,
    ]
    assert decisions[0].annotation == decisions[1].annotation == CONFLICT_NOTICE


def test_conflict_notice_omits_values_from_agent_context() -> None:
    backend = FAISSBackend()
    backend.write([
        record("a", "The owner for Lumen is Cedar."),
        record("b", "The owner for Lumen is Birch."),
    ])
    agent = LocalConversationAgent(backend, generator=None, engine=ConflictQuarantineEngine())
    messages, _ = agent._messages("Who owns Lumen?", backend.search("Lumen"))
    assert CONFLICT_NOTICE in messages[0]["content"]
    assert "Cedar" not in messages[0]["content"]
    assert "Birch" not in messages[0]["content"]
