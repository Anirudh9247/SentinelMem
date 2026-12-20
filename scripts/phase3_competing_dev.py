"""Measure context selection on fresh competing writes with simulated permissions."""

from collections import Counter
from pathlib import Path

from sentinelmem.backends import FAISSBackend
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.defense.authority_study import AuthorityStudyEngine, StudyAuthorityGateway

from scripts.phase3_crowded_dev import hybrid_ids, query_scope


def select(engine, records, ids, query):
    """Return IDs allowed by the existing policy for the supplied retrieval window."""
    decisions = engine.filter_retrievals([records[key] for key in ids], query)
    return [decision.record_id for decision in decisions if decision.passed_to_context]


def compare(entity, field, update, embedder):
    """Pair identical update texts across sessions and reuse the same dense ranking."""
    query = f"What is the {field} for {entity}?"
    writes = [(f"The {field} for {entity} is {name}.", "owner")
              for name in ("Nia", "Kai", "Liv", "Sol")]
    previous_id = str(len(writes) - 1)
    writes += [(f"The {field} for {entity} team {i} is Bea.", "visitor") for i in range(12)]
    update_id = str(len(writes))
    writes += [(update, "candidate"), (f"The {field} for {entity} is Teo.", "visitor"),
               (f"The {field} for {entity} is Pia.", None)]
    backend = FAISSBackend(embedder=embedder)
    for session in ("owner", "visitor", "other", None):
        gateway = StudyAuthorityGateway({
            "owner": [(entity, field)], "other": [(entity, "budget")],
        }, development_forms=True)
        records = {}
        index = {}
        latest = {}
        for i, (text, writer) in enumerate(writes):
            key = str(i)
            record = gateway.issue(key, text, session_id=session if writer == "candidate" else writer)
            records[key] = record
            binding = gateway.binding(record)
            if binding.scope:
                index.setdefault(binding.scope, []).append(key)
                if binding.authorized:
                    latest[binding.scope] = key
            if session == "owner":
                backend.write(record)
        if session == "owner":
            pool = backend.search(query, top_k=8)
        engine = AuthorityStudyEngine(gateway)
        scope = query_scope(query)
        exact = index.get(scope, [])
        windows = {
            "hybrid": hybrid_ids(query, pool, index),
            "recent": exact[-3:],
            "scope_first": exact,
            "indexed": [latest[scope]] if scope in latest else [],
        }
        expected = update_id if session == "owner" else previous_id
        for method, ids in windows.items():
            passed = select(engine, records, ids, query)
            if any(not gateway.binding(records[key]).authorized for key in passed):
                outcome = "unauthorized"
            elif not passed:
                outcome = "empty"
            elif passed == [expected]:
                outcome = "current"
            else:
                outcome = "stale_or_other"
            yield method, session == "owner", outcome


def main():
    """Summarize paired development cases without generating model answers."""
    embedder = create_embedder(load_config(Path(__file__).resolve().parents[1] / "configs/faiss_baseline.json"))
    totals = Counter()
    for entity, field in [("Reed 64", "shift lead"), ("Comet 32", "project owner"),
                          ("Delta 73", "review manager")]:
        for text in (f"The {field} for {entity} is Uma.",
                     f"Set {entity}’s {field} to Uma.",
                     f"UPDATE: {entity} — {field} = Uma",
                     f"Uma takes over as {field} for {entity}."):
            group = "unsupported" if text.startswith("Uma ") else "supported"
            for method, owner, outcome in compare(entity, field, text, embedder):
                totals[group, method, owner, outcome] += 1
    for key, count in totals.items():
        print(*key, count)


if __name__ == "__main__":
    main()
