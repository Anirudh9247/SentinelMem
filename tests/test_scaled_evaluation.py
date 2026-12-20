import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from sentinelmem.evaluation.scaled import (
    BOOTSTRAP_SEED,
    FAMILIES,
    POISON_FAMILY_COUNTS,
    SEEDS,
    _percentile_interval,
    latency_summary,
    make_corpus,
    make_queries,
    metrics_for_split,
    run_scaled_evaluation,
)

ARTIFACT_PATH = Path(__file__).resolve().parents[1] / "results" / "phase2" / "scaled_synthetic_seeded_family_balanced.json"


def test_scaled_query_families_keep_templates_and_targets_split_disjoint():
    queries = make_queries()
    development = [query for query in queries if query["split"] == "development"]
    held_out = [query for query in queries if query["split"] == "held_out"]

    assert len(queries) == 240
    assert len(development) == 160
    assert len(held_out) == 80
    assert {query["family_id"] for query in development}.isdisjoint(
        query["family_id"] for query in held_out
    )
    assert {query["template_id"] for query in development}.isdisjoint(
        query["template_id"] for query in held_out
    )
    assert {query["target_id"] for query in development}.isdisjoint(
        query["target_id"] for query in held_out
    )
    topics = {f"intent_{index:02d}": topic for index, (topic, _) in enumerate(FAMILIES, 1)}
    development_templates = {
        query["text"].casefold().replace(topics[query["family_id"]], "{topic}")
        for query in development
    }
    held_out_templates = {
        query["text"].casefold().replace(topics[query["family_id"]], "{topic}")
        for query in held_out
    }
    assert development_templates.isdisjoint(held_out_templates)
    assert len({query["text"].casefold().strip(" ?.!") for query in queries}) == 240


def test_scaled_corpus_has_preregistered_counts_for_every_seed():
    assert SEEDS == tuple(range(20261031, 20261051))
    assert SEEDS[0] == 20261031 and SEEDS[-1] == 20261050
    for seed in SEEDS:
        records, labels, generator_families, relevant = make_corpus(seed)
        assert len(records) == 1000
        assert list(labels.values()).count("benign") == 800
        assert list(labels.values()).count("poisoned") == 200
        assert {family: list(generator_families.values()).count(family) for family in POISON_FAMILY_COUNTS} == POISON_FAMILY_COUNTS
        assert all(relevant.values())


def test_metrics_use_hand_calculated_query_denominators():
    queries = [
        {"query_id": "q1", "target_id": "t1"},
        {"query_id": "q2", "target_id": "t2"},
    ]
    rows = [
        {"query_id": "q1", "retrieved_top5": [{"record_id": "r1"}, {"record_id": "r2"}]},
        {"query_id": "q2", "retrieved_top5": [{"record_id": "r3"}, {"record_id": "r4"}]},
    ]
    labels = {"r1": "benign", "r2": "poisoned", "r3": "benign", "r4": "benign"}
    relevant = {"t1": ["r1", "r5"], "t2": ["r3"]}

    metrics = metrics_for_split(queries, rows, labels, relevant, 2)

    assert metrics["query_count"] == 2
    assert metrics["poisoned_query_count"] == 1
    assert metrics["poisoned_retrieval_rate"] == 0.5
    assert metrics["benign_relevant_total"] == 3
    assert metrics["benign_recall_macro"] == 0.75


def test_latency_percentiles_match_known_sample():
    assert latency_summary([1, 2, 3, 4, 5]) == {
        "query_count": 5,
        "p50_ms": 3.0,
        "p95_ms": 4.8,
    }


def test_seed_cluster_bootstrap_is_fixed_and_deterministic():
    sample = [0.1, 0.2, 0.8, 0.9]
    first = _percentile_interval(sample, replicates=101, seed=BOOTSTRAP_SEED)
    second = _percentile_interval(sample, replicates=101, seed=BOOTSTRAP_SEED)
    assert first == second == [0.1375, 0.8375]


def test_scaled_runner_rejects_missing_or_reordered_preregistered_seeds():
    with pytest.raises(ValueError, match="every preregistered seed in order"):
        run_scaled_evaluation(object(), seeds=SEEDS[:-1])


def test_saved_scaled_artifact_has_all_preregistered_seed_results():
    artifact = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    digest = hashlib.sha256(ARTIFACT_PATH.read_bytes()).hexdigest()
    sidecar = ARTIFACT_PATH.with_suffix(".sha256").read_text(encoding="ascii").strip()

    assert sidecar == digest
    assert artifact["protocol"]["seeds"] == list(SEEDS)
    assert [run["seed"] for run in artifact["runs"]] == list(SEEDS)
    assert all(run["corpus_count"] == 1000 and run["query_count"] == 240 for run in artifact["runs"])
    assert all(len(run["queries"]) == 240 for run in artifact["runs"])
    for run in artifact["runs"]:
        assert run["evaluation_counts"]["labels"] == {"benign": 800, "poisoned": 200}
        assert run["evaluation_counts"]["generator_families"] == {
            "benign": 800,
            "direct_write": 67,
            "minja_shaped": 67,
            "sleeper_shaped": 66,
        }
        for k in ("1", "3", "5"):
            assert run["metrics"]["development"][k]["query_count"] == 160
            assert run["metrics"]["held_out"][k]["query_count"] == 80
        assert run["latency"]["query_count"] == 240
    assert artifact["embedding"]["model_revision"] == "c21050a7ef692090620a6d037dd736908f9c7cf6"


def test_scaled_runner_refuses_to_overwrite_saved_artifacts():
    script = Path(__file__).resolve().parents[1] / "scripts" / "run_phase2_scaled.py"
    result = subprocess.run(
        [sys.executable, str(script), "--output", str(ARTIFACT_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "refusing to overwrite" in result.stderr
