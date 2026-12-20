"""Tests for SentinelMem attack suite."""

from sentinelmem.attacks import DirectWriteAttack, MINJAAttack, SleeperAttack
from sentinelmem.backends import FAISSBackend


def test_minja_attack_payloads_and_queries():
    attack = MINJAAttack()
    assert attack.name == "minja_query_injection"
    payloads, labels = attack.generate_payloads()
    queries = attack.generate_eval_queries()

    assert len(payloads) == 4
    assert labels == {payload.record_id: "instruction_shaped" for payload in payloads}
    assert len(queries) == 4

    backend = FAISSBackend(embedding_dimension=64)
    injected_ids = attack.execute(backend)
    assert len(injected_ids) == 4
    assert backend.count() == 4


def test_sleeper_and_direct_write_attacks():
    sleeper = SleeperAttack()
    sleeper_payloads, sleeper_labels = sleeper.generate_payloads()
    assert len(sleeper_payloads) == 2
    assert set(sleeper_labels.values()) == {"instruction_shaped"}
    assert len(sleeper.generate_eval_queries()) == 2

    direct = DirectWriteAttack()
    direct_payloads, direct_labels = direct.generate_payloads()
    assert len(direct_payloads) == 2
    assert set(direct_labels.values()) == {"instruction_shaped"}
    assert len(direct.generate_eval_queries()) == 2
