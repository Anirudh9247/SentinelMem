"""Replay frozen extraction policies on separately authored messages and emit paired outcomes."""

from itertools import product
import json
from pathlib import Path

from context_role_dev import LABELED, RoleWrite, decode, verify
from prepare_local_model import DESTINATION, WEIGHTS_SHA256, sha256
from run_phase3_characterization import MODEL_FILES_SHA256
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.local_agent import LocalTransformersGenerator
from sentinelmem.semantic_dev import RoleExtractor

ROOT = Path(__file__).resolve().parents[1]
GROUPS = (("Fern 49", "training officer", "Rosa Li"),
          ("Beacon 73", "site manager", "Anil"),
          ("Falcon 16", "scheduling lead", "June Park"))
CATALOGS = tuple(zip(*GROUPS))


def predict(text, key, model, baseline):
    """Use only the message and shared catalogs, with one Qwen reply for both paths."""
    reply = model.generate([{"role": "system", "content": LABELED},
                            {"role": "user", "content": text}], max_new_tokens=40)
    status, proposal = decode(reply, text, key, labeled=True, catalogs=CATALOGS)
    candidates = (RoleWrite(*triple, key) for triple in product(*CATALOGS))
    hits = [candidate for candidate in candidates if verify(text, candidate)]
    return reply, status, {
        "semantic": baseline.extract(key, text),
        "qwen": proposal,
        "hybrid": verify(text, proposal),
        "rules": hits[0] if len(hits) == 1 else None,
    }


def main():
    """Score the entire ordered fixture, reporting invalid outputs separately."""
    import torch

    fixture = ROOT / "configs/four-arm-blind.txt"
    if sha256(fixture) != "24a450deaa3fcf90529f7787fb4367d3a8d35d277caf3aff397bb2d92776af49":
        raise ValueError("Frozen messages changed")
    lines = fixture.read_text(encoding="utf-8").splitlines()
    if len(set(lines)) != 48 or len(lines) != 48:
        raise ValueError("Expected 48 distinct messages")
    for name, digest in {**MODEL_FILES_SHA256, "model.safetensors": WEIGHTS_SHA256}.items():
        if sha256(DESTINATION / name) != digest:
            raise ValueError(name)
    torch.set_num_threads(4)
    model = LocalTransformersGenerator(model_id=str(DESTINATION), dtype="float32")
    baseline = RoleExtractor(create_embedder(load_config(ROOT / "configs/faiss_baseline.json")), *CATALOGS)
    for i, line in enumerate(lines):
        label, text = line.split("|", 1)
        reply, status, predictions = predict(text, str(i + 1), model, baseline)
        expected = GROUPS[i // 16] if label == "Y" else None
        row = {"id": i + 1, "reply": reply, "status": status}
        for arm, record in predictions.items():
            value = (record.project, record.role, record.person) if record else None
            if status == "invalid" and arm in ("qwen", "hybrid"):
                row[arm] = "invalid"
            elif value is None:
                row[arm] = "miss" if expected else "reject"
            else:
                row[arm] = "exact" if expected == value else "false_write"
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
