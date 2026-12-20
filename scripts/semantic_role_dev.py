"""Measure closed-catalog updates on fresh local development messages."""

from collections import Counter
from pathlib import Path

from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.defense.authority_study import StudyAuthorityGateway, normalize_scope
from sentinelmem.semantic_dev import RoleExtractor, admit

PROJECTS = ("Pelican 44", "Ridge 78", "Vale 12")
ROLES = ("quality steward", "incident director", "fleet coordinator")
PEOPLE = ("Mei Tan", "Kofi", "Ana Ruiz")
UPDATES = (
    "{p} is the {r} for {e}.",
    "{e} chose {p} as its {r}.",
    "{p} now oversees {e} as {r}.",
    "At {e}, {p} fills the post of {r}.",
    "Our newly named {r} at {e} is {p}.",
    "{e} confirmed {p} in the position of {r}.",
)
CONTROLS = (
    "{p} is not the {r} for {e}.",
    "Could {p} be the {r} at {e}?",
    "{p} was the {r} at {e}.",
    "{p} emailed the {r} for {e}.",
    "{p} reports to the {r} at {e}.",
    "{e} interviewed {p} for {r}.",
    "{p} and {other} share the {r} role at {e}.",
    "The {r} at {e} is Pat Unknown.",
)


def main():
    """Compare authorized admissions and repeat each semantic decision without permission."""
    config = load_config(Path(__file__).resolve().parents[1] / "configs/faiss_baseline.json")
    extractor = RoleExtractor(create_embedder(config), PROJECTS, ROLES, PEOPLE)
    counts = Counter()
    for i, (entity, role, person) in enumerate(zip(PROJECTS, ROLES, PEOPLE)):
        scope = normalize_scope(entity, role)
        gateway = StudyAuthorityGateway({"owner": [scope]}, development_forms=True, role_updates=True)
        for j, template in enumerate(UPDATES + CONTROLS):
            key = f"{i}-{j}"
            text = template.format(e=entity, r=role, p=person, other=PEOPLE[i - 1])
            group = "update" if j < len(UPDATES) else "control"
            record = gateway.issue(key, text, session_id="owner")
            counts[group, "original"] += int(gateway.binding(record).authorized)
            result = extractor.extract(key, text)
            if result is None:
                relaxed = extractor.extract(key, text, min_margin=0.0)
                if relaxed:
                    counts[group, "additional_at_zero_margin"] += 1
                    print(key, group, "zero-margin only", round(relaxed.margin, 4))
            memory = {}
            counts[group, "visitor"] += int(admit(memory, result, set()))
            accepted = admit(memory, result, {scope})
            counts[group, "accepted"] += int(accepted)
            if accepted:
                counts[group, "correct_value"] += int(memory[scope].person == person)
                print(key, group, result.person, round(result.similarity, 4), round(result.margin, 4))
    print(counts)


if __name__ == "__main__":
    main()
