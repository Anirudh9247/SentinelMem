"""Check the development reranker on fixed dense search results."""

from scripts.phase3_crowded_dev import depth_comparison, hybrid_ids, rerank
from scripts.phase3_competing_dev import compare
from sentinelmem.backends.base import SearchResult
from sentinelmem.embeddings import HashEmbedder


def test_competing_writes_preserve_latest_authorized_record_before_truncation():
    rows = list(compare("Bay", "lead", "Set Bay’s lead to Uma.", HashEmbedder()))
    assert len(rows) == 16
    assert all(outcome != "unauthorized" for _, _, outcome in rows)
    assert [outcome for method, _, outcome in rows if method == "scope_first"] == ["current"] * 4
    assert [outcome for method, _, outcome in rows if method == "indexed"] == ["current"] * 4
    assert [outcome for method, _, outcome in rows if method == "recent"] == ["current"] + ["empty"] * 3


def test_unparsed_authorized_update_is_counted_as_a_miss():
    rows = compare("Bay", "lead", "Uma takes over as lead for Bay.", HashEmbedder())
    assert [outcome for method, owner, outcome in rows if method == "scope_first" and owner] == [
        "stale_or_other"
    ]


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


def test_hybrid_recovers_missing_ids_and_preserves_dense_order():
    query = "What is the lead for Cove?"
    pool = [SearchResult(key, "note", "user_supplied", 1 / i)
            for i, key in enumerate(["other", "b", "a", "last"], 1)]
    index = {("cove", "lead"): ["a", "b", "outside", "extra"],
             ("cove", "region"): ["wrong"]}
    assert hybrid_ids(query, pool, index) == ["b", "a", "outside"]
    assert hybrid_ids(query, pool[:1], index) == ["a", "b", "outside"]
    assert hybrid_ids(query, pool, {}) == ["other", "b", "a"]
    assert hybrid_ids("Who leads Cove?", pool, index) == ["other", "b", "a"]
    assert hybrid_ids(query, pool, {("cove", "lead"): ["a"]}) == ["a", "other", "b"]


def test_depth_sweep_respects_cutoffs_and_final_three():
    query = "What is the lead for Cove?"
    pool = [
        SearchResult(str(i), f"User: The lead for Cove team {i} is Ren.", "user_supplied", 1 / i)
        for i in range(1, 43)
    ]
    for rank in (8, 9, 16, 17, 32, 33, 42):
        ranking = pool.copy()
        ranking[rank - 1] = SearchResult("target", "User: The lead for Cove is Lin.",
                                         "user_supplied", 1 / rank)
        assert depth_comparison(query, ranking, "target") == {
            depth: rank <= depth for depth in (8, 16, 32, 42)
        }
    assert not any(depth_comparison(query, pool, "4").values())
