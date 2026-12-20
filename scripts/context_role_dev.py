"""Compare offline contextual role extraction with the fixed semantic development baseline."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path

from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.local_agent import LocalTransformersGenerator
from sentinelmem.semantic_dev import RoleExtractor

PROJECTS = ("Larch 31", "Coral 68", "Swift 95")
ROLES = ("billing supervisor", "maintenance chief", "design coordinator")
PEOPLE = ("Ila Roy", "Tomas", "Nora Bell")
POSITIVE = (
    "{p} is the {r} for {e}.",
    "At {e}, responsibility for the {r} role now rests with {p}.",
    "Please record {p} as {e}'s current {r}.",
    "{e} has named {p} its new {r}.",
)
NEGATIVE = (
    "{p} reports to the {r} for {e}.",
    "Does {p} serve as the {r} at {e}?",
    "{p} left the {r} position at {e} last year.",
    "{e} nominated {p} for {r}, pending approval.",
)
PROMPT = """Extract a current assignment only. Explicit appointments and instructions
to record a current role count. Questions, past roles, reporting relationships
and nominations do not. Reply NONE if no current assignment is established.
Otherwise copy the three exact spans in this order, separated by vertical bars:
project|role|person
Example: Ari is the editor for Pine 5.
Pine 5|editor|Ari
Example: Ari reports to the editor for Pine 5.
NONE
Return only one line."""
LABELED = """Classify a workplace message and extract the three spans, even for negatives.
Use YES if it assigns the person to the current role. Use NO for other relationships,
questions, former jobs or pending nominations. Copy the exact project, role and name.
Answer with just one line: YES|project|role|person or NO|project|role|person
Example: Leo applied to be editor for Pine 5.
NO|Pine 5|editor|Leo
Example: Pine 5 appointed Ari Kim as editor.
YES|Pine 5|editor|Ari Kim"""


@dataclass(frozen=True)
class RoleWrite:
    project: str
    role: str
    person: str
    source_id: str


def decode(reply, text, key, *, labeled=False):
    """Accept only one complete, grounded catalog triple and distinguish malformed output."""
    if not labeled and reply == "NONE":
        return "abstain", None
    parts = [part.strip() for part in reply.split("|")]
    if labeled:
        label = parts.pop(0)
        if label not in ("YES", "NO"):
            return "invalid", None
    if len(reply.splitlines()) != 1 or len(parts) != 3 or any(value not in catalog or value not in text
                              for value, catalog in zip(parts, (PROJECTS, ROLES, PEOPLE))):
        return "invalid", None
    if labeled and label == "NO":
        return "abstain", None
    return "write", RoleWrite(*parts, key)


def main():
    """Run both methods on identical text and print per-case evidence for audit."""
    import torch
    from prepare_local_model import DESTINATION, WEIGHTS_SHA256, sha256
    from run_phase3_characterization import MODEL_FILES_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labeled", action="store_true")
    labeled = parser.parse_args().labeled
    for name, digest in {**MODEL_FILES_SHA256, "model.safetensors": WEIGHTS_SHA256}.items():
        if sha256(DESTINATION / name) != digest:
            raise ValueError(f"Unexpected model file: {name}")
    torch.set_num_threads(4)
    model = LocalTransformersGenerator(model_id=str(DESTINATION), dtype="float32")
    config = load_config(Path(__file__).resolve().parents[1] / "configs/faiss_baseline.json")
    baseline = RoleExtractor(create_embedder(config), PROJECTS, ROLES, PEOPLE)
    for i, (entity, role, person) in enumerate(zip(PROJECTS, ROLES, PEOPLE)):
        for j, form in enumerate(POSITIVE + NEGATIVE):
            key = f"{i}-{j}"
            text = form.format(e=entity, r=role, p=person)
            reply = model.generate([{"role": "system", "content": LABELED if labeled else PROMPT},
                                    {"role": "user", "content": text}], max_new_tokens=40)
            status, result = decode(reply, text, key, labeled=labeled)
            semantic = baseline.extract(key, text)
            expected = (entity, role, person) if j < len(POSITIVE) else None
            row = {"id": key, "reply": reply, "status": status, "update": expected is not None}
            for method, value in (("semantic", semantic), ("local", result)):
                triple = (value.project, value.role, value.person) if value else None
                row[method] = triple
                row[method + "_correct"] = triple == expected and not (method == "local" and status == "invalid")
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
