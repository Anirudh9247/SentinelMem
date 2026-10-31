"""Generate the preregistered paired retrieval-filter comparison artifact."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from sentinelmem.artifacts import write_artifact
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.evaluation.paired import run_paired_evaluation


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE = ROOT / "results" / "phase2" / "scaled_synthetic_seeded_family_balanced.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "faiss_baseline.json")
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "phase2" / "paired_defense_comparison.json")
    args = parser.parse_args()
    sidecar_path = args.output.with_suffix(".sha256")
    if args.output.exists() or sidecar_path.exists():
        parser.error(f"refusing to overwrite an existing artifact or hash: {args.output}")
    baseline_digest = hashlib.sha256(args.baseline.read_bytes()).hexdigest()
    expected_digest = args.baseline.with_suffix(".sha256").read_text(encoding="ascii").strip()
    if baseline_digest != expected_digest:
        parser.error("the W3 baseline artifact hash does not match its sidecar")
    config = load_config(args.config)
    config["embedding"]["local_files_only"] = True
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    result = run_paired_evaluation(create_embedder(config), baseline)
    result["baseline_artifact"] = {
        "path": args.baseline.relative_to(ROOT).as_posix(),
        "sha256": baseline_digest,
    }
    result["config"] = config
    result["config_sha256"] = hashlib.sha256(
        json.dumps(config, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    write_artifact(args.output, result)
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    sidecar_path.write_text(digest, encoding="ascii")
    print(f"Wrote paired comparison for {len(result['runs'])} seeds to {args.output}")
    print(json.dumps(result["summary"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
