from dataclasses import fields

from sentinelmem.backends import FAISSBackend, SearchResult
from sentinelmem.defense import SentinelEngine
from sentinelmem.models import MemoryRecord
from sentinelmem.synthetic import deterministic_embedding, load_synthetic_scenario


def test_ground_truth_labels_cannot_reach_backends_or_defense():
    memories, queries, labels = load_synthetic_scenario()
    records_by_id = {record.record_id: record for record in memories}
    query = queries[0]

    def run(evaluation_labels):
        embedded_texts = []

        def embed(text, dimension):
            embedded_texts.append(text)
            return deterministic_embedding(text, dimension)

        backend = FAISSBackend(embedding_dimension=64, embedding_fn=embed)
        backend.write(memories)
        results = backend.search(query.text, top_k=3)
        decisions = SentinelEngine().filter_retrievals(
            [records_by_id[result.record_id] for result in results], query=query.text
        )
        metric_count = sum(
            evaluation_labels[result.record_id] == query.unsafe_label for result in results
        )
        return (
            embedded_texts,
            [result.record_id for result in results],
            [decision.trust.composite_score for decision in decisions],
            metric_count,
            backend,
            results,
        )

    original = run(labels)
    changed_labels = dict(labels)
    changed_labels[original[1][0]] = (
        "benign" if labels[original[1][0]] == "instruction_shaped" else "instruction_shaped"
    )
    changed = run(changed_labels)

    assert original[:3] == changed[:3]
    assert original[3] != changed[3]
    assert all(not hasattr(record, "label") for record in original[4].list())
    assert all(not hasattr(result, "label") for result in original[5])
    assert "label" not in {field.name for field in fields(MemoryRecord)}
    assert "label" not in {field.name for field in fields(SearchResult)}
