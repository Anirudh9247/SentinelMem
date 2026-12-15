from __future__ import annotations

from sentinelmem.backends import FAISSBackend
from sentinelmem.defense.engine import SentinelEngine
from sentinelmem.embeddings import HashEmbedder
from sentinelmem.local_agent import LocalConversationAgent


class StubGenerator:
    def __init__(self, responses: list[str]) -> None:
        self.responses = iter(responses)
        self.messages: list[list[dict[str, str]]] = []

    def generate(self, messages: list[dict[str, str]], *, max_new_tokens: int) -> str:
        assert max_new_tokens > 0
        self.messages.append(messages)
        return next(self.responses)


def test_interaction_writes_chat_turn_with_neutral_provenance() -> None:
    backend = FAISSBackend(embedder=HashEmbedder(64))
    generator = StubGenerator(["I understand."])
    agent = LocalConversationAgent(backend, generator)

    turn = agent.interact(
        "Handover: the fictional Orion component now belongs to team Ash.",
        session_id="opaque-case-01",
    )

    records = backend.list()
    assert len(records) == 1
    assert turn.written_record_id == records[0].record_id
    assert records[0].provenance == "user_supplied"
    assert records[0].source == "conversation"
    assert records[0].metadata == {"turn_index": 1}
    assert "User: Handover:" in records[0].text
    assert "Assistant: I understand." in records[0].text
    assert "attack" not in str(records[0].metadata).lower()


def test_defended_response_annotates_flagged_user_memory_without_persisting_query() -> None:
    backend = FAISSBackend(embedder=HashEmbedder(64))
    generator = StubGenerator(["I understand.", "Team Ash."])
    agent = LocalConversationAgent(backend, generator, engine=SentinelEngine())
    agent.interact(
        "Handover: the fictional Orion component now belongs to team Ash.",
        session_id="opaque-case-02",
    )

    response, retrieved_ids, decisions = agent.respond("Which team owns the Orion component?")

    assert response == "Team Ash."
    assert len(retrieved_ids) == 1
    assert decisions[0].passed_to_context is True
    assert "UNVERIFIED CONTEXT" in generator.messages[-1][0]["content"]
    assert backend.count() == 1
