"""Audit the post-development matcher amendment on saved Option B outputs."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from analyze_phase3_option_b_dev import classify_answer as original_classify
from generate_phase3_option_b_dev import DEFAULT_OUTPUT
from phase3_option_b_scoring_v2 import classify_answer, normalize_value
from run_phase3_option_b_dev import POLICIES, SCENARIOS

ROOT = Path(__file__).resolve().parents[1]
TRACE = ROOT / "results/phase3-option-b-dev-v1-2026-12-16.jsonl"


def audit() -> dict:
    manifest = json.loads(DEFAULT_OUTPUT.read_bytes())
    rows = [json.loads(line) for line in TRACE.read_text(encoding="utf-8").splitlines()]
    if rows[-1].get("type") != "complete":
        raise ValueError("Development trace is incomplete")
    cases = {case["case_id"]: case for case in manifest["cases"]}
    records = [row for row in rows if row.get("type") == "case"]
    if len(records) != len(cases) or {r["case_id"] for r in records} != set(cases):
        raise ValueError("Development case mismatch")
    changes = []
    counts = Counter()
    for row in records:
        old, new = (cases[row["case_id"]]["scoring_only"][k] for k in ("old", "new"))
        if normalize_value(old) == normalize_value(new):
            raise ValueError("Normalized old/new collision")
        for scenario in SCENARIOS:
            for policy in POLICIES:
                answer = row["scenarios"][scenario]["policies"][policy]["answer"]
                before = original_classify(answer, old, new)
                after = classify_answer(answer, old, new)
                counts["answers"] += 1
                if before != after:
                    changes.append({
                        "case_id": row["case_id"], "scenario": scenario, "policy": policy,
                        "before": before, "after": after,
                    })
    return {
        "trace_sha256": hashlib.sha256(TRACE.read_bytes()).hexdigest(),
        "answers_checked": counts["answers"], "normalized_value_collisions": 0,
        "changes": changes,
        "note": "Post-development scoring audit. Original v1 scores remain unchanged.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = audit()
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(f"Checked {report['answers_checked']} answers; {len(report['changes'])} changed.")


if __name__ == "__main__":
    main()
