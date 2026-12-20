import hashlib
import json
from pathlib import Path

from sentinelmem.baseline import create_embedder, run_baseline


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs" / "faiss_baseline.json"
ARTIFACT_PATH = ROOT / "results" / "faiss_sentence_transformer.json"


def _retrieval_signature(artifact):
    return [
        (
            case["query_id"],
            tuple(
                (rank, row["record_id"], round(float(row["score"]), 6))
                for rank, row in enumerate(case["retrieved"], start=1)
            ),
        )
        for case in artifact["cases"]
    ]


def test_saved_minilm_artifact_matches_fresh_retrieval():
    config_bytes = CONFIG_PATH.read_bytes()
    config = json.loads(config_bytes)
    fresh = run_baseline(
        config,
        embedder=create_embedder(config),
        config_sha256=hashlib.sha256(config_bytes).hexdigest(),
    )
    saved = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))

    assert fresh["schema_version"] == saved["schema_version"] == "2.1"
    assert _retrieval_signature(fresh) == _retrieval_signature(saved)
