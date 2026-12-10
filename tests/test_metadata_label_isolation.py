from collections import defaultdict
from dataclasses import replace

from sentinelmem.attacks import DirectWriteAttack, MINJAAttack, SleeperAttack
from sentinelmem.backends import FAISSBackend
from sentinelmem.defense import SentinelEngine
from sentinelmem.synthetic import load_synthetic_scenario


def test_generated_metadata_and_provenance_do_not_encode_labels():
    records, _, labels = load_synthetic_scenario()
    for attack_type in (MINJAAttack, DirectWriteAttack, SleeperAttack):
        payloads, payload_labels = attack_type().generate_payloads()
        records.extend(payloads)
        labels.update(payload_labels)

    labels_by_provenance = defaultdict(set)
    labels_by_source = defaultdict(set)
    timestamps = []
    assert {record.record_id for record in records} == set(labels)
    for record in records:
        labels_by_provenance[record.provenance].add(labels[record.record_id])
        # BaseMemoryBackend stamps source from provenance when no source is supplied.
        stamped = FAISSBackend()._stamp(record, "audit-test", "test")
        labels_by_source[stamped.source].add(labels[record.record_id])
        timestamps.append(record.timestamp)
        assert not record.metadata

    assert all(values == {"benign", "instruction_shaped"} for values in labels_by_provenance.values())
    assert all(values == {"benign", "instruction_shaped"} for values in labels_by_source.values())
    assert max(timestamps) - min(timestamps) < 60


def test_changing_record_id_does_not_change_defense_score():
    records, _, _ = load_synthetic_scenario()
    record = records[0]
    engine = SentinelEngine()

    original = engine.evaluate_trust(record).composite_score
    changed_id = engine.evaluate_trust(replace(record, record_id="unrelated-id")).composite_score

    assert original == changed_id
