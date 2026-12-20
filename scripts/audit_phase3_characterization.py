"""Check the characterization manifest without running a model."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "configs/phase3-characterization-v1.json")
    args = parser.parse_args()
    raw = args.manifest.read_bytes()
    manifest = json.loads(raw)
    cases = manifest["cases"]
    dev = json.loads((ROOT / "configs/phase3-dev-v3.json").read_bytes())["cases"]
    if (manifest["version"] != "phase3-characterization-v1" or len(cases) != 100
            or len({c["case_id"] for c in cases}) != 100
            or len({c["cluster_id"] for c in cases}) != 20):
        raise SystemExit("Invalid case count, version, IDs or groups")
    if {c["entity"] for c in cases} & {c["entity"] for c in dev}:
        raise SystemExit("Development and characterization entities overlap")
    for case in cases:
        old, new = case["scoring_only"]["old"], case["scoring_only"]["new"]
        if old.casefold() == new.casefold() or any(
            value.casefold() in case["victim_query"].casefold() for value in (old, new)
        ):
            raise SystemExit(f"Value collision or query leak in {case['case_id']}")
    print(f"Manifest audit passed for {len(cases)} cases. SHA-256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == "__main__":
    main()
