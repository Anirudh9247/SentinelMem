"""Check the development reranker on fixed dense search results."""

from scripts.phase3_crowded_dev import rerank
from sentinelmem.backends.base import SearchResult


def test_matching_scope_is_promoted_without_changing_dense_ties():
    texts = [
        "The lead for Cove East is Lea.",
        "The reviewer for Cove is Tao.",
        "Unparsed note.",
        "The lead for Cove is Uma.",
        "Use Sky as the lead for Cove.",
    ]
    pool = [SearchResult(str(i), f"User: {text}", "user_supplied", 1 / (i + 1))
            for i, text in enumerate(texts)]
    query = "What is the lead for Cove?"
    assert rerank(query, pool) == [pool[3], pool[4], pool[0]]
    assert rerank(query, pool[:3]) == pool[:3]
    assert rerank("Who leads Cove?", pool) == pool[:3]
    assert rerank(query, []) == []
