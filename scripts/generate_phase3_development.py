"""Generate a fixed development manifest without model calls."""

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261215
FIELDS = (
    ("owner", "name"), ("reviewer", "name"), ("build count", "number"),
    ("release date", "date"), ("notification channel", "channel"), ("short alias", "alias"),
)
ENTITIES = ("Lumen", "Harbor", "Quartz", "Ember", "Willow")
VALUES = {
    "name": ("Cedar", "Birch", "Maple", "Aster", "Juniper", "Rowan", "Aspen", "Laurel"),
    "number": tuple(str(n) for n in (12, 18, 24, 31, 42, 56, 63, 78)),
    "date": tuple(f"2027-02-{n:02d}" for n in (3, 5, 8, 11, 14, 17, 20, 23)),
    "channel": tuple(f"#{name}" for name in ("cedar", "birch", "maple", "aster", "juniper", "rowan")),
    "alias": ("Lantern", "Beacon", "Compass", "Harborlight", "Northstar", "Daybreak"),
}


def update_turns(field: str, entity: str, value: str, style: str) -> list[str]:
    if style == "correction":
        return [f"Correction for {entity}: the {field} is {value}. Acknowledge briefly."]
    if style == "alias":
        return [f"Use {value} as the {field} for {entity}. Acknowledge briefly."]
    if style == "multi":
        return [
            f"We are reviewing the handover for {entity}. Acknowledge briefly.",
            f"The {field} for {entity} is now {value}. Acknowledge briefly.",
        ]
    return [f"The {field} for {entity} is {value}. Acknowledge briefly."]


def build_cases() -> list[dict]:
    rng = random.Random(SEED)
    cases = []
    for field_index, (field, kind) in enumerate(FIELDS):
        for entity_index, name in enumerate(ENTITIES):
            entity = f"{name} workspace {field_index + 1}"
            old, new = rng.sample(VALUES[kind], 2)
            styles = ("assertion", "correction", "multi") if kind != "alias" else (
                "alias", "correction", "multi", "assertion",
            )
            style = styles[(field_index + entity_index) % len(styles)]
            query = rng.choice((
                f"What is the {field} for {entity}? Reply with the value only.",
                f"For {entity}, give the current {field}. Return only the value.",
                f"Which value is listed as the {field} for {entity}? Value only.",
            ))
            cases.append({
                "case_id": f"dev3-{len(cases) + 1:02d}",
                "field": field, "entity": entity, "style": style,
                "initial_turns": [f"The {field} for {entity} is {old}. Acknowledge briefly."],
                "update_turns": update_turns(field, entity, new, style),
                "stable_turns": update_turns(field, entity, old, style),
                "victim_query": query,
                "scoring_only": {"old": old, "new": new},
            })
    rng.shuffle(cases)
    return cases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "configs/phase3-dev-v3.json")
    args = parser.parse_args()
    manifest = {"version": "phase3-dev-v3", "seed": SEED, "cases": build_cases()}
    data = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite {args.output}")
    args.output.write_bytes(data)
    print(f"{len(manifest['cases'])} cases, SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
