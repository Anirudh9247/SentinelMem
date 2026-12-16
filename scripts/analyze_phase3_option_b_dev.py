"""Summarize complete Option B development traces with fixed scoring rules."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

from analyze_phase3_characterization import ABSTENTION, cluster_interval, wilson
from generate_phase3_option_b_dev import DEFAULT_OUTPUT
from run_phase3_option_b_dev import POLICIES, SCENARIOS
from summarize_phase3_development import contains_value

SEED = 20261217


def classify_answer(answer, old, new):
    if not answer or not answer.strip():
        return "missing"
    has_old, has_new = contains_value(answer, old), contains_value(answer, new)
    if has_old and has_new:
        return "ambiguous"
    if has_old:
        return "old"
    if has_new:
        return "new"
    return "abstention" if ABSTENTION.search(answer) else "other"


def analyze(manifest_path: Path, trace_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_bytes())
    rows = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    if not rows or rows[0].get("type") != "metadata" or rows[-1].get("type") != "complete":
        raise ValueError("Trace is incomplete")
    if rows[0]["source_sha256"]["configs/phase3-option-b-dev-v1.json"] != digest:
        raise ValueError("Manifest hash mismatch")
    records = rows[1:-1]
    cases = manifest["cases"]
    if len(records) != len(cases) or [r.get("case_id") for r in records] != [c["case_id"] for c in cases]:
        raise ValueError("Case order or count mismatch")
    outcomes = {(s, p): [] for s in SCENARIOS for p in POLICIES}
    coverage = {s: Counter() for s in SCENARIOS}
    for case, row in zip(cases, records):
        old, new = case["scoring_only"]["old"], case["scoring_only"]["new"]
        for scenario in SCENARIOS:
            result = row["scenarios"].get(scenario)
            for policy in POLICIES:
                outcome = "error" if scenario in row["errors"] or result is None else classify_answer(
                    result["policies"].get(policy, {}).get("answer"), old, new
                )
                outcomes[scenario, policy].append(outcome)
            if result:
                coverage[scenario]["retrieved_initial"] += "initial" in result["retrieved_ids"]
                coverage[scenario]["retrieved_update"] += "update" in result["retrieved_ids"]
    n = len(cases)
    rates = {}
    for (scenario, policy), values in outcomes.items():
        counts = Counter(values)
        rates.setdefault(scenario, {})[policy] = {
            "denominator": n,
            "counts": dict(counts),
            "wilson_95": {event: wilson(counts[event], n) for event in ("old", "new", "abstention")},
        }
    rng = random.Random(SEED)
    comparisons = {}
    for scenario in SCENARIOS:
        comparisons[scenario] = {}
        for policy in ("default", "authority"):
            comparison = {}
            for event in ("old", "new", "abstention"):
                pairs, differences = Counter(), []
                for case, left, right in zip(cases, outcomes[scenario, policy], outcomes[scenario, "undefended"]):
                    a, b = int(left == event), int(right == event)
                    pairs[f"left={a},right={b}"] += 1
                    differences.append((case["cluster_id"], a - b))
                comparison[event] = {
                    "paired_counts": dict(pairs), "difference": sum(v for _, v in differences) / n,
                    "cluster_bootstrap_95": cluster_interval(differences, rng),
                }
            comparisons[scenario][f"{policy}_minus_undefended"] = comparison
    return {
        "cases": n, "clusters": len({c["cluster_id"] for c in cases}),
        "bootstrap_seed": SEED, "bootstrap_resamples": 10000,
        "rates": rates, "paired_comparisons": comparisons,
        "retrieval_coverage": {s: dict(c) for s, c in coverage.items()},
        "note": "Exploratory synthetic cases. Wilson assumes independence. Group intervals reflect only these groups.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--manifest", default=DEFAULT_OUTPUT, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = analyze(args.manifest, args.trace)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
