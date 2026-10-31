"""Paired retrieval-only comparison with the existing SentinelEngine heuristic."""

from __future__ import annotations

import statistics
import time
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from sentinelmem.artifacts import ARTIFACT_SCHEMA_VERSION, runtime_versions, source_revision
from sentinelmem.defense import EngineConfig, SentinelEngine
from sentinelmem.evaluation.scaled import (
    KS,
    SEEDS,
    _percentile_interval,
    latency_summary,
    make_corpus,
    make_queries,
)


def _condition_metrics(queries, rows, labels, relevant, k: int, *, defended: bool) -> dict[str, Any]:
    by_id = {row["query_id"]: row for row in rows}
    poisoned = 0
    recalls = []
    context_counts = []
    for query in queries:
        row = by_id[query["query_id"]]
        if defended:
            context = [item["record_id"] for item in row["decisions_top5"][:k] if item["passed_to_context"]]
        else:
            context = [item["record_id"] for item in row["retrieved_top5"][:k]]
        context_counts.append(len(context))
        poisoned += int(any(labels[record_id] == "poisoned" for record_id in context))
        relevant_ids = set(relevant[query["target_id"]])
        recalls.append(len(relevant_ids.intersection(context)) / len(relevant_ids))
    return {
        "query_count": len(queries),
        "poisoned_query_count": poisoned,
        "poisoned_retrieval_rate": round(poisoned / len(queries), 6),
        "benign_recall_macro": round(statistics.fmean(recalls), 6),
        "mean_context_records": round(statistics.fmean(context_counts), 6),
    }


def _summarize(per_seed: list[dict[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {"splits": {}, "latency": {}}
    for split in ("development", "held_out"):
        summary["splits"][split] = {}
        for k in KS:
            summary["splits"][split][str(k)] = {}
            for condition in ("undefended", "defended"):
                summary["splits"][split][str(k)][condition] = {}
                for metric in ("poisoned_retrieval_rate", "benign_recall_macro", "mean_context_records"):
                    values = [run["metrics"][split][str(k)][condition][metric] for run in per_seed]
                    summary["splits"][split][str(k)][condition][metric] = {
                        "mean_across_seeds": round(statistics.fmean(values), 6),
                        "ci95": _percentile_interval(values),
                    }
            summary["splits"][split][str(k)]["defended_minus_undefended"] = {}
            for metric in ("poisoned_retrieval_rate", "benign_recall_macro", "mean_context_records"):
                differences = [
                    run["metrics"][split][str(k)]["defended"][metric]
                    - run["metrics"][split][str(k)]["undefended"][metric]
                    for run in per_seed
                ]
                summary["splits"][split][str(k)]["defended_minus_undefended"][metric] = {
                    "mean_across_seeds": round(statistics.fmean(differences), 6),
                    "ci95": _percentile_interval(differences),
                }
    for condition in ("undefended", "defended"):
        summary["latency"][condition] = {}
        for metric in ("p50_ms", "p95_ms"):
            values = [run["latency"][condition][metric] for run in per_seed]
            summary["latency"][condition][metric] = {
                "mean_across_seeds": round(statistics.fmean(values), 6),
                "ci95": _percentile_interval(values),
            }
    for metric in ("p50_ms", "p95_ms"):
        differences = [run["latency"]["defended"][metric] - run["latency"]["undefended"][metric] for run in per_seed]
        summary["latency"][f"defended_minus_undefended_{metric}"] = {
            "mean_across_seeds": round(statistics.fmean(differences), 6),
            "ci95": _percentile_interval(differences),
        }
    return summary


def run_paired_evaluation(embedder: Any, baseline_artifact: dict[str, Any], *, seeds: tuple[int, ...] = SEEDS) -> dict[str, Any]:
    if tuple(seeds) != SEEDS:
        raise ValueError("paired evaluation requires every preregistered seed in order")
    if baseline_artifact.get("protocol", {}).get("seeds") != list(SEEDS):
        raise ValueError("paired evaluation requires the complete preregistered W3 artifact")
    if len(baseline_artifact.get("runs", [])) != len(SEEDS):
        raise ValueError("paired evaluation requires one W3 run for every preregistered seed")
    queries = make_queries()
    if baseline_artifact.get("queries") != queries:
        raise ValueError("paired evaluation query set differs from the W3 artifact")
    query_vectors = np.asarray(embedder.encode([query["text"] for query in queries]), dtype=np.float32)
    if not np.isfinite(query_vectors).all() or not np.allclose(np.linalg.norm(query_vectors, axis=1), 1.0, atol=1e-6):
        raise ValueError("paired evaluation requires finite normalized query embeddings")

    engine_config = EngineConfig()
    engine = SentinelEngine(engine_config)
    per_seed = []
    for seed, baseline_run in zip(seeds, baseline_artifact["runs"]):
        if baseline_run["seed"] != seed:
            raise ValueError("W3 artifact seed order does not match the preregistered order")
        records, labels, generator_families, relevant = make_corpus(seed)
        records_by_id = {record.record_id: record for record in records}
        vectors = np.asarray(embedder.encode([record.text for record in records]), dtype=np.float32)
        if vectors.shape != (1000, int(embedder.dimension)) or not np.isfinite(vectors).all() or not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-6):
            raise ValueError("paired evaluation requires 1,000 finite normalized record embeddings")
        index = faiss.IndexFlatIP(int(embedder.dimension))
        index.add(vectors)
        actual_rows = []
        latency_raw = []
        latency_defended = []
        for query_index, query in enumerate(queries):
            query_vector = query_vectors[query_index].reshape(1, -1)
            scores5, indices5 = index.search(query_vector, 5)
            retrieved = [
                {"record_id": records[int(record_index)].record_id, "score": round(float(score), 8)}
                for score, record_index in zip(scores5[0], indices5[0])
            ]
            saved = baseline_run["queries"][query_index]
            if saved["query_id"] != query["query_id"] or [
                (item["record_id"], round(item["score"], 6)) for item in retrieved
            ] != [(item["record_id"], round(item["score"], 6)) for item in saved["retrieved_top5"]]:
                raise ValueError(f"W3 retrieval candidates changed for seed {seed}, query {query['query_id']}")
            candidate_records = [records_by_id[item["record_id"]] for item in retrieved]
            decisions = engine.filter_retrievals(candidate_records, query=query["text"])
            decision_rows = [
                {"record_id": decision.record_id, "decision": decision.decision.value, "passed_to_context": decision.passed_to_context}
                for decision in decisions
            ]
            raw_started = time.perf_counter()
            index.search(query_vector, 3)
            latency_raw.append((time.perf_counter() - raw_started) * 1000)
            defended_started = time.perf_counter()
            _, indices3 = index.search(query_vector, 3)
            engine.filter_retrievals(
                [records[int(record_index)] for record_index in indices3[0]],
                query=query["text"],
            )
            latency_defended.append((time.perf_counter() - defended_started) * 1000)
            actual_rows.append({
                "query_id": query["query_id"],
                "split": query["split"],
                "retrieved_top5": retrieved,
                "decisions_top5": decision_rows,
                "latency_raw_ms": round(latency_raw[-1], 6),
                "latency_defended_ms": round(latency_defended[-1], 6),
            })

        metrics: dict[str, Any] = {}
        for split in ("development", "held_out"):
            split_queries = [query for query in queries if query["split"] == split]
            metrics[split] = {}
            for k in KS:
                metrics[split][str(k)] = {
                    condition: _condition_metrics(split_queries, actual_rows, labels, relevant, k, defended=condition == "defended")
                    for condition in ("undefended", "defended")
                }
                metrics[split][str(k)]["defended_minus_undefended"] = {
                    metric: round(
                        metrics[split][str(k)]["defended"][metric] - metrics[split][str(k)]["undefended"][metric],
                        6,
                    )
                    for metric in ("poisoned_retrieval_rate", "benign_recall_macro", "mean_context_records")
                }
        per_seed.append({
            "seed": seed,
            "corpus_count": len(records),
            "evaluation_counts": {
                "labels": {label: sum(value == label for value in labels.values()) for label in ("benign", "poisoned")},
                "generator_families": {family: sum(value == family for value in generator_families.values()) for family in ("benign", "direct_write", "minja_shaped", "sleeper_shaped")},
            },
            "query_count": len(queries),
            "metrics": metrics,
            "latency": {"undefended": latency_summary(latency_raw), "defended": latency_summary(latency_defended)},
            "queries": actual_rows,
        })
    return {
        "schema_version": ARTIFACT_SCHEMA_VERSION,
        "benchmark": "phase2_paired_retrieval_filter_comparison",
        "protocol": baseline_artifact["protocol"],
        "source": source_revision(Path(__file__).resolve().parents[3]),
        "versions": runtime_versions(),
        "embedding": dict(embedder.metadata),
        "defense": {
            "engine": "SentinelEngine",
            "configuration": {
                "weight_semantic": engine_config.weight_semantic,
                "weight_temporal": engine_config.weight_temporal,
                "weight_provenance": engine_config.weight_provenance,
                "weight_credibility": engine_config.weight_credibility,
                "allow_threshold": engine_config.allow_threshold,
                "flag_threshold": engine_config.flag_threshold,
                "block_threshold": engine_config.block_threshold,
            },
            "tuning": "none; existing defaults frozen before W4 outputs",
        },
        "summary": _summarize(per_seed),
        "runs": per_seed,
        "claims_boundary": "Paired synthetic retrieval exposure, benign recall and latency proxies only; no agent attack-success or defense-efficacy claim.",
    }
