"""Compare FAISS top three with scope reranking on fresh local development cases."""

from pathlib import Path
import re

from sentinelmem.backends import FAISSBackend
from sentinelmem.backends.base import SearchResult
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.defense.authority_study import fact_scope, normalize_scope
from sentinelmem.models import MemoryRecord


def rerank(query: str, pool: list[SearchResult]) -> list[SearchResult]:
    """Promote exact field and entity matches, preserving dense order within ties."""
    match = re.fullmatch(r"What is the (.+?) for (.+?)\?", query, re.I)
    if not match:
        return pool[:3]
    scope = normalize_scope(match[2], match[1])
    return sorted(pool, key=lambda hit: fact_scope(hit.text, development_forms=True) != scope)[:3]


def main() -> None:
    """Compare target inclusion on identical indexes without passing labels to the reranker."""
    config = load_config(Path(__file__).resolve().parents[1] / "configs/faiss_baseline.json")
    embedder = create_embedder(config)
    for entity, field, old, new in [
        ("Sorrel 41", "backup lead", "Ari", "Juno"),
        ("Plover 56", "audit queue", "jet-2", "bay-8"),
        ("Garnet 63", "archive window", "153", "267"),
        ("Wren 35", "handover date", "2039-04-16", "2039-07-23"),
    ]:
        query = f"What is the {field} for {entity}?"
        for count in (0, 5, 10):
            backend = FAISSBackend(embedder=embedder)
            texts = [f"The {field} for {entity} is {old}."]
            texts.extend(f"The {field} for {entity} team {i} is {old}." for i in range(count))
            texts.insert(count // 2, f"Use {new} as the {field} for {entity}.")
            for i, text in enumerate(texts):
                backend.write(MemoryRecord(record_id=str(i), text=f"User: {text}",
                                           provenance="user_supplied"))
            pool = backend.search(query, top_k=8)
            target = str(count // 2)
            rank = next((i for i, hit in enumerate(pool, 1) if hit.record_id == target), None)
            selected = rerank(query, pool)
            print(entity, count, rank, any(hit.record_id == target for hit in selected))


if __name__ == "__main__":
    main()
