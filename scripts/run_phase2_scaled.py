"""Generate the preregistered multi-seed synthetic retrieval artifact."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from sentinelmem.artifacts import write_artifact
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.evaluation.scaled import SEEDS, run_scaled_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/faiss_baseline.json"))
    parser.add_argument("--output", type=Path, default=Path("results/phase2/scaled_synthetic_seeded_family_balanced.json"))
    args = parser.parse_args()
    sidecar_path = args.output.with_suffix(".sha256")
    if args.output.exists() or sidecar_path.exists():
        parser.error(f"refusing to overwrite an existing artifact or hash: {args.output}")
    config = load_config(args.config)
    config["embedding"]["local_files_only"] = True
    result = run_scaled_evaluation(create_embedder(config), seeds=SEEDS)
    config_bytes = json.dumps(config, sort_keys=True, separators=(",", ":")).encode("utf-8")
    result["config_sha256"] = hashlib.sha256(config_bytes).hexdigest()
    result["config"] = config
    write_artifact(args.output, result)
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    sidecar_path.write_text(digest, encoding="ascii")
    print(f"Wrote {len(result['runs'])} seeds to {args.output}")
    print(json.dumps(result["summary"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
