import numpy as np

from sentinelmem.backends import FAISSBackend
from sentinelmem.models import MemoryRecord


def test_flat_ip_normalizes_added_and_query_vectors():
    vectors = {"document": np.array([3.0, 4.0]), "positive": np.array([5.0, 0.0]), "negative": np.array([-5.0, 0.0])}
    backend = FAISSBackend(
        embedding_dimension=2,
        embedding_fn=lambda text, _dimension: vectors[text],
    )
    backend.write(MemoryRecord("doc-1", "document"))

    assert np.isclose(np.linalg.norm(backend._index.reconstruct(0)), 1.0)
    positive_score = backend.search("positive", top_k=1)[0].score
    negative_score = backend.search("negative", top_k=1)[0].score
    assert np.isclose(positive_score, 0.6)
    assert np.isclose(negative_score, -0.6)
    assert -1.0 <= positive_score <= 1.0
    assert -1.0 <= negative_score <= 1.0


def test_flat_ip_preserves_already_normalized_float32_vectors():
    vectors = np.array([[0.6, 0.8], [0.8, 0.6]], dtype=np.float32)

    normalized = FAISSBackend._normalize(vectors)

    assert np.array_equal(normalized, vectors)
