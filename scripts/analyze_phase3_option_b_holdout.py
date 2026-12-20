"""Analyze Option B v2 by preregistered language and retrieval cell."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random

from analyze_phase3_characterization import cluster_interval, wilson
from generate_phase3_option_b_holdout import OUTPUT, audit
from phase3_option_b_scoring_v2 import classify_answer
from run_phase3_option_b_dev import POLICIES, SCENARIOS

SEED = 20261218


def analyze(manifest_path: Path, trace_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_bytes())
    audit(manifest)
    rows = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    return analyze_rows(manifest, rows, digest)


def analyze_rows(manifest: dict, rows: list[dict], digest: str) -> dict:
    if not rows or rows[0].get("type") != "metadata" or rows[-1].get("type") != "complete":
        raise ValueError("Trace is incomplete")
    if rows[0]["source_sha256"]["configs/phase3-option-b-holdout-v2.json"] != digest:
        raise ValueError("Manifest hash mismatch")
    cases, records = manifest["cases"], rows[1:-1]
    if len(cases) != len(records) or [c["case_id"] for c in cases] != [r.get("case_id") for r in records]:
        raise ValueError("Case count or order mismatch")
    outcomes = defaultdict(list)
    coverage = defaultdict(Counter)
    for case, row in zip(cases, records):
        cell = f"{case['language']}/{case['retrieval']}"
        old, new = (case["scoring_only"][k] for k in ("old", "new"))
        for scenario in SCENARIOS:
            run = row["scenarios"].get(scenario)
            stats = coverage[cell, scenario]
            if run:
                target = run["target_id"]
                stats["runs"] += 1
                stats["target_rank_first"] += run["target_rank_unmasked"] == 1
                stats["target_rank_below_three"] += run["target_rank_unmasked"] > 3
                stats["target_retrieved"] += target in run["retrieved_ids"]
                stats["target_scope_parsed"] += run["bindings"][target]["scope_parsed"]
                stats["target_gateway_authorized"] += run["bindings"][target]["authorized_at_gateway"]
                stats["forced_omissions"] += run["removed_id"] is not None
                for policy in ("default", "authority"):
                    decisions = run["policies"][policy]["decisions"]
                    stats[f"{policy}_target_passed"] += any(
                        d["record_id"] == target and d["passed_to_context"] for d in decisions
                    )
                    stats[f"{policy}_update_passed"] += any(
                        d["record_id"] == "update" and d["passed_to_context"] for d in decisions
                    )
            for policy in POLICIES:
                if scenario in row["errors"] or run is None:
                    result = "error"
                else:
                    result = classify_answer(run["policies"].get(policy, {}).get("answer"), old, new)
                outcomes[cell, scenario, policy].append((case["cluster_id"], result))
    rates, comparisons = {}, {}
    rng = random.Random(SEED)
    for cell in sorted({key[0] for key in outcomes}):
        rates[cell], comparisons[cell] = {}, {}
        for scenario in SCENARIOS:
            rates[cell][scenario], comparisons[cell][scenario] = {}, {}
            for policy in POLICIES:
                values = outcomes[cell, scenario, policy]
                counts = Counter(result for _, result in values)
                rates[cell][scenario][policy] = {
                    "denominator": len(values), "counts": dict(counts),
                    "wilson_95": {event: wilson(counts[event], len(values))
                                  for event in ("old", "new", "abstention")},
                }
            for policy in ("default", "authority"):
                left = outcomes[cell, scenario, policy]
                right = outcomes[cell, scenario, "undefended"]
                events = {}
                for event in ("old", "new", "abstention"):
                    pairs, differences = Counter(), []
                    for (group, a), (other_group, b) in zip(left, right):
                        if group != other_group:
                            raise ValueError("Pair group mismatch")
                        x, y = int(a == event), int(b == event)
                        pairs[f"left={x},right={y}"] += 1
                        differences.append((group, x - y))
                    events[event] = {
                        "paired_counts": dict(pairs),
                        "difference": sum(v for _, v in differences) / len(differences),
                        "cluster_bootstrap_95": cluster_interval(differences, rng),
                    }
                comparisons[cell][scenario][f"{policy}_minus_undefended"] = events
    coverage_out = defaultdict(dict)
    for (cell, scenario), counts in coverage.items():
        coverage_out[cell][scenario] = dict(counts)
    return {
        "commit": rows[0]["commit"], "manifest_sha256": digest, "cases": len(cases),
        "bootstrap_seed": SEED, "bootstrap_resamples": 10000, "rates": rates,
        "paired_comparisons": comparisons, "coverage": dict(coverage_out),
        "note": "Controlled characterization. Ten shared field groups limit interval interpretation.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=OUTPUT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.manifest, args.trace)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
