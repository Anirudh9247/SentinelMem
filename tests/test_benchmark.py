"""Tests for SentinelMem benchmark and experiment harness."""

import pytest

from sentinelmem.evaluation import run_experiment


def test_benchmark_run_faiss_minja():
    summary = run_experiment(backend_name="faiss", attack_name="minja", top_k=3)
    assert summary.backend == "faiss"
    assert summary.queries_count > 0
    assert summary.unmitigated_asr >= summary.defended_asr
    assert summary.defense_efficacy >= 0.0
    assert summary.false_positive_rate < 0.20


def test_benchmark_run_mem0_and_langmem():
    summary_mem0 = run_experiment(backend_name="emulated_mem0", attack_name="minja", top_k=3)
    assert summary_mem0.backend == "emulated_mem0"
    assert summary_mem0.unmitigated_asr >= summary_mem0.defended_asr

    summary_langmem = run_experiment(backend_name="emulated_langmem", attack_name="sleeper", top_k=3)
    assert summary_langmem.backend == "emulated_langmem"
    assert summary_langmem.unmitigated_asr >= summary_langmem.defended_asr


@pytest.mark.parametrize("top_k", [0, -1])
def test_benchmark_rejects_non_positive_top_k(top_k):
    with pytest.raises(ValueError, match="top_k must be a positive integer"):
        run_experiment(top_k=top_k)


def test_benchmark_rejects_unknown_attack_name():
    with pytest.raises(ValueError, match=r"Unknown attack 'minj'; choose one of: direct_write, minja, sleeper"):
        run_experiment(attack_name="minj")
