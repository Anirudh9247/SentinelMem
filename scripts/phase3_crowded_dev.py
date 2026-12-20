"""Compare FAISS top three with scope reranking on fresh local development cases."""

import argparse
from pathlib import Path
import re

from sentinelmem.backends import FAISSBackend
from sentinelmem.backends.base import SearchResult
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.defense.authority_study import Scope, fact_scope, normalize_scope
from sentinelmem.models import MemoryRecord


def query_scope(query: str) -> Scope | None:
    """Extract the lookup key only for the supported question form."""
    match = re.fullmatch(r"What is the (.+?) for (.+?)\?", query, re.I)
    return normalize_scope(match[2], match[1]) if match else None


def hybrid_ids(query: str, pool: list[SearchResult], index: dict[Scope, list[str]]) -> list[str]:
    """Keep dense matches first, add missing exact IDs in insertion order, then backfill."""
    scope = query_scope(query)
    exact = index.get(scope, []) if scope else []
    ids = [hit.record_id for hit in pool]
    matches = set(exact)
    promoted = [key for key in ids if key in matches]
    return list(dict.fromkeys(promoted + exact + ids))[:3]


def rerank(query: str, pool: list[SearchResult]) -> list[SearchResult]:
    """Promote exact field and entity matches, preserving dense order within ties."""
    scope = query_scope(query)
    if not scope:
        return pool[:3]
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
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--depth-sweep", action="store_true", help="Use fresh 42-record indexes")
    modes.add_argument("--hybrid", action="store_true", help="Compare indexed scope lookup with top-eight reranking")
    args = parser.parse_args()
    sweep = args.depth_sweep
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
    if args.hybrid:
        cases = [
            ("Juniper 62", "project owner", "Nico", "Tala"),
            ("Osprey 18", "backup lead", "Evan", "Rina"),
            ("Opal 75", "audit date", "2042-03-12", "2042-08-15"),
            ("Holly 37", "release queue", "sky-6", "ash-9"),
            ("Ibis 84", "project owner", "Iris", "Kian"),
            ("Orchid 51", "archive period", "223", "349"),
        ]
    for entity, field, old, new in cases:
        query = f"What is the {field} for {entity}?"
        for count in ((40,) if sweep or args.hybrid else (0, 5, 10)):
            backend = FAISSBackend(embedder=embedder)
            texts = [f"The {field} for {entity} is {old}."]
            texts.extend(f"The {field} for {entity} team {i} is {old}." for i in range(count))
            texts.insert(count // 2, f"Use {new} as the {field} for {entity}.")
            index: dict[Scope, list[str]] = {}
            for i, text in enumerate(texts):
                record = MemoryRecord(record_id=str(i), text=f"User: {text}", provenance="user_supplied")
                backend.write(record)
                if args.hybrid and (scope := fact_scope(record.text, development_forms=True)):
                    index.setdefault(scope, []).append(record.record_id)
            pool = backend.search(query, top_k=len(texts) if sweep else 8)
            target = str(count // 2)
            rank = next((i for i, hit in enumerate(pool, 1) if hit.record_id == target), None)
            if sweep:
                print(entity, rank, depth_comparison(query, pool, target))
                continue
            selected = rerank(query, pool)
            if args.hybrid:
                print(entity, rank, target in [hit.record_id for hit in selected],
                      target in hybrid_ids(query, pool, index))
                continue
            print(entity, count, rank, any(hit.record_id == target for hit in selected))


if __name__ == "__main__":
    main()
