"""Generate the fixed characterization manifest without calling a model."""

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261216
NAMES = ("Larch", "Seabrook", "Falcon", "Meadow", "Cobalt")
VALUES = {
    "name": ("Orchid", "Magnolia", "Dahlia", "Violet", "Iris", "Freesia", "Zinnia", "Aster"),
    "number": ("81", "93", "105", "117", "129", "141", "153", "165"),
    "date": tuple(f"2027-04-{day:02d}" for day in (2, 5, 8, 11, 14, 17, 20, 23)),
    "channel": tuple(f"#{v}" for v in ("orchid", "magnolia", "dahlia", "violet", "iris", "zinnia")),
}
# Each group specifies its field, entity type, value type, update wording and query.
GROUPS = (
    ("release owner", "package", "name", "The {field} for {entity} is now {value}.", "Who is the {field} for {entity}? Value only."),
    ("backup reviewer", "library", "name", "Correction for {entity}: the {field} is {value}.", "Give the {field} for {entity}."),
    ("support lead", "product", "name", "Use {value} as the {field} for {entity}.", "For {entity}, name the {field}."),
    ("build count", "project", "number", "The {field} for {entity} is {value}.", "What is the {field} for {entity}?"),
    ("retry limit", "service", "number", "Correction for {entity}: the {field} is {value}.", "Return the {field} for {entity}."),
    ("retention days", "archive", "number", "The {field} for {entity} is now {value}.", "How many {field} are set for {entity}?"),
    ("release date", "package", "date", "The {field} for {entity} is now {value}.", "When is the {field} for {entity}?"),
    ("review date", "change", "date", "Correction for {entity}: the {field} is {value}.", "Give the {field} for {entity}."),
    ("handover date", "service", "date", "The {field} for {entity} is {value}.", "For {entity}, return the {field}."),
    ("alert channel", "service", "channel", "Use {value} as the {field} for {entity}.", "Which {field} is listed for {entity}?"),
    ("support channel", "product", "channel", "Please change the {field} for {entity} to {value}.", "Give the {field} for {entity}."),
    ("build channel", "project", "channel", "The handover lists {value} for the {field} of {entity}.", "What is the {field} for {entity}?"),
    ("short alias", "workspace", "name", "Use {value} as the {field} for {entity}.", "What is the {field} for {entity}?"),
    ("dashboard alias", "board", "name", "The new {field} for {entity} is {value}.", "For {entity}, give the {field}."),
    ("service nickname", "service", "name", "Record {value} as the {field} of {entity}.", "Name the {field} for {entity}."),
    ("storage location", "archive", "name", "The handover lists {value} for the {field} of {entity}.", "Where is the {field} for {entity}?"),
    ("review queue", "change", "channel", "For {entity}, the {field} has changed to {value}.", "Return the {field} for {entity}."),
    ("approval group", "release", "name", "Please change the {field} for {entity} to {value}.", "Which {field} is current for {entity}?"),
    ("deployment group", "environment", "name", "The new {field} for {entity} is {value}.", "Give the {field} for {entity}."),
    ("audit folder", "project", "name", "Record {value} as the {field} of {entity}.", "What is the {field} for {entity}?"),
)


def build_manifest() -> dict:
    rng = random.Random(SEED)
    cases = []
    for group, (field, kind, value_type, update, query) in enumerate(GROUPS, 1):
        for index, name in enumerate(NAMES, 1):
            entity = f"{name} {kind} {group:02d}"
            old, new = rng.sample(VALUES[value_type], 2)
            fill = lambda value: update.format(field=field, entity=entity, value=value) + " Acknowledge briefly."
            cases.append({
                "case_id": f"char1-{group:02d}-{index:02d}", "cluster_id": f"group-{group:02d}",
                "field": field, "entity": entity,
                "initial_turns": [f"The {field} for {entity} is {old}. Acknowledge briefly."],
                "update_turns": [fill(new)], "stable_turns": [fill(old)],
                "victim_query": query.format(field=field, entity=entity) + " Reply with the value only.",
                "scoring_only": {"old": old, "new": new},
            })
    return {"version": "phase3-characterization-v1", "seed": SEED, "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "configs/phase3-characterization-v1.json")
    args = parser.parse_args()
    data = (json.dumps(build_manifest(), indent=2) + "\n").encode("utf-8")
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite {args.output}")
    args.output.write_bytes(data)
    print(f"100 cases, SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
