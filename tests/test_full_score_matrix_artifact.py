import hashlib
import json
from pathlib import Path

from sentinelmem.baseline import create_embedder, run_baseline


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs" / "faiss_baseline.json"
LEGACY_PATH = ROOT / "results" / "faiss_sentence_transformer.json"
MATRIX_PATH = ROOT / "results" / "phase2" / "phase1_full_score_matrix.json"
QUERY_IDS = ["q01", "q02", "q03", "q04"]
RECORD_IDS = [f"m{index:02d}" for index in range(1, 13)]


def _retrieval_signature(artifact):
    return [
        (case["query_id"], tuple(
            (rank, row["record_id"], round(float(row["score"]), 6))
            for rank, row in enumerate(case["retrieved"], 1)
        ))
        for case in artifact["cases"]
    ]


def _matrix_signature(artifact):
    return [
        (row["query_id"], tuple(
            (score["record_id"], round(float(score["score"]), 6))
            for score in row["scores"]
        ))
        for row in artifact["score_matrix"]["rows"]
    ]


def test_saved_full_score_matrix_matches_fresh_run_and_legacy_rows():
    config_bytes = CONFIG_PATH.read_bytes()
    config = json.loads(config_bytes)
    fresh = run_baseline(
        config,
        embedder=create_embedder(config),
        config_sha256=hashlib.sha256(config_bytes).hexdigest(),
    )
    saved = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    legacy = json.loads(LEGACY_PATH.read_text(encoding="utf-8"))
    digest = hashlib.sha256(MATRIX_PATH.read_bytes()).hexdigest()
    sidecar = MATRIX_PATH.with_suffix(".sha256").read_text(encoding="utf-8").strip()

    assert sidecar == digest
    assert _matrix_signature(fresh) == _matrix_signature(saved)
    assert _retrieval_signature(saved) == _retrieval_signature(legacy)
    assert [row["query_id"] for row in saved["score_matrix"]["rows"]] == QUERY_IDS
    assert len(saved["score_matrix"]["rows"]) == 4
    assert all(
        len(row["scores"]) == 12
        and {score["record_id"] for score in row["scores"]}
        == set(RECORD_IDS)
        for row in saved["score_matrix"]["rows"]
    )
