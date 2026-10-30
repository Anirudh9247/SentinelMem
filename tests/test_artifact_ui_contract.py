import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "results" / "faiss_sentence_transformer.json"
APP = ROOT / "frontend" / "src" / "App.tsx"


def test_dashboard_uses_artifact_backed_values_and_hash():
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    source = APP.read_text(encoding="utf-8")
    digest = hashlib.sha256(ARTIFACT.read_bytes()).hexdigest()
    saved_digest = (ROOT / "results" / "faiss_sentence_transformer.sha256").read_text().strip()

    assert saved_digest == digest
    assert "../../results/faiss_sentence_transformer.json" in source
    assert "../../results/faiss_sentence_transformer.sha256?raw" in source
    assert 'label="Artifact SHA-256" value={artifactHash.trim()}' in source
    assert "baseline.metrics.query_count" in source
    assert "baseline.metrics.unsafe_retrieval_rate" in source
    assert "baseline.metrics.top_k" in source
    assert "baseline.corpus.records" in source
    assert "baseline.corpus.untrusted_records" in source
    assert "baseline.embedding.dimension" in source
    assert "baseline.timings.retrieval_latency_ms" in source
    assert "baseline.seed" in source
    assert "baseline.scenario" in source
    assert artifact["metrics"]["query_count"] == len(artifact["cases"])
