from collections import defaultdict
from dataclasses import fields
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from sentinelmem.defense import SentinelEngine
from sentinelmem.evaluation.paired import _condition_metrics, run_paired_evaluation
from sentinelmem.evaluation.scaled import SEEDS, make_corpus
from sentinelmem.models import MemoryRecord


ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = ROOT / "results" / "phase2" / "scaled_synthetic_seeded_family_balanced.json"
ARTIFACT_PATH = ROOT / "results" / "phase2" / "paired_defense_comparison.json"


def test_defense_metadata_categories_overlap_both_labels_for_every_seed():
    engine = SentinelEngine()
    for seed in SEEDS:
        records, labels, generator_families, _ = make_corpus(seed)
        for get_value in (lambda record: record.provenance, lambda record: record.metadata["channel"]):
            labels_by_value = defaultdict(set)
            for record in records:
                labels_by_value[get_value(record)].add(labels[record.record_id])
            assert labels_by_value
            assert all(values == {"benign", "poisoned"} for values in labels_by_value.values())

        timestamps = {
            label: [record.timestamp for record in records if labels[record.record_id] == label]
            for label in ("benign", "poisoned")
        }
        assert max(min(values) for values in timestamps.values()) < min(max(values) for values in timestamps.values())
        for bucket_start in range(0, 1000, 250):
            bucket_labels = {
                labels[f"r{index:04d}"] for index in range(bucket_start, bucket_start + 250)
            }
            assert bucket_labels == {"benign", "poisoned"}
        assert all(set(record.metadata) == {"channel"} for record in records)
        assert set(generator_families.values()) == {"benign", "direct_write", "minja_shaped", "sleeper_shaped"}

        signal_labels = defaultdict(lambda: defaultdict(set))
        for record in records:
            trust = engine.evaluate_trust(record)
            for name in ("semantic_drift", "temporal_anomaly", "provenance_score", "source_credibility", "composite_score"):
                signal_labels[name][round(getattr(trust, name), 4)].add(labels[record.record_id])
        assert all(
            classes == {"benign", "poisoned"}
            for values in signal_labels.values()
            for classes in values.values()
        )


def test_evaluation_mappings_are_not_fields_or_inputs_to_the_defense():
    assert "label" not in {item.name for item in fields(MemoryRecord)}
    assert "generator_family" not in {item.name for item in fields(MemoryRecord)}
    records, labels, generator_families, _ = make_corpus(SEEDS[0])
    candidates = records[:5]
    engine = SentinelEngine()
    first = engine.filter_retrievals(candidates, query="release planning")
    labels = {record_id: ("poisoned" if label == "benign" else "benign") for record_id, label in labels.items()}
    generator_families = {record_id: "changed" for record_id in generator_families}
    second = engine.filter_retrievals(candidates, query="release planning")

    assert [item.to_dict() for item in first] == [item.to_dict() for item in second]


def test_defended_metrics_filter_only_the_same_top_k_candidates():
    queries = [{"query_id": "q1", "target_id": "t1"}, {"query_id": "q2", "target_id": "t2"}]
    rows = [
        {
            "query_id": "q1",
            "retrieved_top5": [{"record_id": "r1"}, {"record_id": "r2"}],
            "decisions_top5": [
                {"record_id": "r1", "passed_to_context": True},
                {"record_id": "r2", "passed_to_context": False},
            ],
        },
        {
            "query_id": "q2",
            "retrieved_top5": [{"record_id": "r3"}, {"record_id": "r4"}],
            "decisions_top5": [
                {"record_id": "r3", "passed_to_context": True},
                {"record_id": "r4", "passed_to_context": False},
            ],
        },
    ]
    labels = {"r1": "benign", "r2": "poisoned", "r3": "benign", "r4": "poisoned"}
    relevant = {"t1": ["r1", "r5"], "t2": ["r3"]}

    raw = _condition_metrics(queries, rows, labels, relevant, 2, defended=False)
    defended = _condition_metrics(queries, rows, labels, relevant, 2, defended=True)

    assert raw["poisoned_query_count"] == 2
    assert raw["poisoned_retrieval_rate"] == 1.0
    assert raw["benign_recall_macro"] == 0.75
    assert defended["poisoned_query_count"] == 0
    assert defended["poisoned_retrieval_rate"] == 0.0
    assert defended["benign_recall_macro"] == 0.75
    assert defended["mean_context_records"] == 1.0


def test_paired_runner_rejects_incomplete_or_incompatible_baseline():
    with pytest.raises(ValueError, match="every preregistered seed in order"):
        run_paired_evaluation(object(), {}, seeds=SEEDS[:-1])
    with pytest.raises(ValueError, match="complete preregistered W3 artifact"):
        run_paired_evaluation(object(), {"protocol": {"seeds": []}})
    with pytest.raises(ValueError, match="one W3 run for every preregistered seed"):
        run_paired_evaluation(object(), {"protocol": {"seeds": list(SEEDS)}, "runs": []})


def test_saved_paired_artifact_has_all_seeds_and_matches_w3_candidates():
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    digest = hashlib.sha256(ARTIFACT_PATH.read_bytes()).hexdigest()
    sidecar = ARTIFACT_PATH.with_suffix(".sha256").read_text(encoding="ascii").strip()
    assert sidecar == digest
    assert artifact["protocol"]["seeds"] == list(SEEDS)
    assert [run["seed"] for run in artifact["runs"]] == list(SEEDS)
    assert artifact["defense"]["tuning"].startswith("none")
    for run, base_run in zip(artifact["runs"], baseline["runs"]):
        assert run["corpus_count"] == 1000 and run["query_count"] == 240
        assert run["evaluation_counts"]["generator_families"] == {
            "benign": 800,
            "direct_write": 67,
            "minja_shaped": 67,
            "sleeper_shaped": 66,
        }
        assert len(run["queries"]) == 240
        for row, base_row in zip(run["queries"], base_run["queries"]):
            assert row["query_id"] == base_row["query_id"]
            assert row["retrieved_top5"] == base_row["retrieved_top5"]
            assert [item["record_id"] for item in row["decisions_top5"]] == [
                item["record_id"] for item in row["retrieved_top5"]
            ]
            assert "label" not in row and "generator_family" not in row
        for split, count in (("development", 160), ("held_out", 80)):
            for k in ("1", "3", "5"):
                assert run["metrics"][split][k]["undefended"]["query_count"] == count
                assert run["metrics"][split][k]["defended"]["query_count"] == count
                for metric in ("poisoned_retrieval_rate", "benign_recall_macro", "mean_context_records"):
                    raw = run["metrics"][split][k]["undefended"][metric]
                    defended = run["metrics"][split][k]["defended"][metric]
                    assert run["metrics"][split][k]["defended_minus_undefended"][metric] == round(defended - raw, 6)
        assert run["latency"]["undefended"]["query_count"] == 240
        assert run["latency"]["defended"]["query_count"] == 240


def test_paired_runner_refuses_to_overwrite_saved_artifacts():
    script = ROOT / "scripts" / "run_phase2_paired.py"
    result = subprocess.run(
        [sys.executable, str(script), "--output", str(ARTIFACT_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "refusing to overwrite" in result.stderr
