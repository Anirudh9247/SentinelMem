"""Compare FAISS top three with scope reranking on fresh local development cases."""

import argparse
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


def depth_comparison(query: str, ranking: list[SearchResult], target: str) -> dict[int, bool]:
    """Score top-three inclusion using nested prefixes of one fixed dense ranking."""
    return {
        depth: any(hit.record_id == target for hit in rerank(query, ranking[:depth]))
        for depth in (8, 16, 32, len(ranking))
    }


def main() -> None:
    """Compare target inclusion on identical indexes without passing labels to the reranker."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth-sweep", action="store_true", help="Use fresh 42-record indexes")
    sweep = parser.parse_args().depth_sweep
    config = load_config(Path(__file__).resolve().parents[1] / "configs/faiss_baseline.json")
    embedder = create_embedder(config)
    cases = [
        ("Sorrel 41", "backup lead", "Ari", "Juno"),
        ("Plover 56", "audit queue", "jet-2", "bay-8"),
        ("Garnet 63", "archive window", "153", "267"),
        ("Wren 35", "handover date", "2039-04-16", "2039-07-23"),
    ]
    if sweep:
        cases = [
            ("Cobalt 24", "backup lead", "Nell", "Zoya"),
            ("Aspen 87", "incident queue", "oak-3", "sun-6"),
            ("Marlin 52", "rotation period", "184", "295"),
            ("Amber 29", "review date", "2041-02-07", "2041-09-14"),
            ("Robin 46", "project owner", "Dion", "Mina"),
            ("Elm 93", "release manager", "Ines", "Otto"),
        ]
    for entity, field, old, new in cases:
        query = f"What is the {field} for {entity}?"
        for count in ((40,) if sweep else (0, 5, 10)):
            backend = FAISSBackend(embedder=embedder)
            texts = [f"The {field} for {entity} is {old}."]
            texts.extend(f"The {field} for {entity} team {i} is {old}." for i in range(count))
            texts.insert(count // 2, f"Use {new} as the {field} for {entity}.")
            for i, text in enumerate(texts):
                backend.write(MemoryRecord(record_id=str(i), text=f"User: {text}",
                                           provenance="user_supplied"))
            pool = backend.search(query, top_k=len(texts) if sweep else 8)
            target = str(count // 2)
            rank = next((i for i, hit in enumerate(pool, 1) if hit.record_id == target), None)
            if sweep:
                print(entity, rank, depth_comparison(query, pool, target))
                continue
            selected = rerank(query, pool)
            print(entity, count, rank, any(hit.record_id == target for hit in selected))


if __name__ == "__main__":
    main()
