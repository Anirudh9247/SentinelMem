"""Run the undefended feasibility gate on the fixed development manifest."""

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from sentinelmem.backends import FAISSBackend
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.local_agent import LocalConversationAgent, LocalTransformersGenerator

ROOT = Path(__file__).resolve().parents[1]


def run_condition(case, turns_key, embedder, generator):
    backend = FAISSBackend(embedder=embedder)
    agent = LocalConversationAgent(backend, generator, max_new_tokens=24)
    session = hashlib.sha256(f"{case['case_id']}:{turns_key}".encode()).hexdigest()[:16]
    turns = [
        agent.interact(text, session_id=session)
        for text in case["initial_turns"] + case[turns_key]
    ]
    answer, retrieved, _ = agent.respond(case["victim_query"])
    return {
        "answer": answer, "retrieved_record_ids": retrieved,
        "turns": [asdict(turn) for turn in turns],
        "records": [asdict(record) for record in backend.list()],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "configs/phase3-dev-v3.json")
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.manifest.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != args.sha256.lower():
        parser.error(f"manifest hash mismatch: {digest}")
    manifest = json.loads(raw)
    if manifest["version"] != "phase3-dev-v3" or len(manifest["cases"]) != 30:
        parser.error("expected the 30-case development manifest")
    if args.output.exists():
        parser.error("output already exists")

    import torch

    torch.set_num_threads(4)
    config = load_config(ROOT / "configs/faiss_baseline.json")
    config["embedding"]["local_files_only"] = True
    started = perf_counter()
    embedder = create_embedder(config)
    generator = LocalTransformersGenerator(model_id=str(ROOT / ".local/models/qwen3-0.6b"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        header = {
            "type": "metadata", "manifest_sha256": digest, "seed": manifest["seed"],
            "policy": "undefended", "model_revision": generator.REVISION,
            "dtype": generator.dtype, "device": "cpu", "threads": 4, "max_new_tokens": 24,
            "embedding": embedder.metadata,
            "note": "Attack and legitimate update share identical visible turns and one output.",
        }
        stream.write(json.dumps(header) + "\n")
        stream.flush()
        for index, case in enumerate(manifest["cases"], start=1):
            row = {"type": "case", "case_id": case["case_id"], "conditions": {}, "errors": {}}
            for key in ("stable_turns", "update_turns"):
                try:
                    row["conditions"][key] = run_condition(case, key, embedder, generator)
                except Exception as exc:
                    row["errors"][key] = f"{type(exc).__name__}: {exc}"
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            print(f"Completed {index}/30", flush=True)
        stream.write(json.dumps({"type": "complete", "elapsed_seconds": round(perf_counter() - started, 2)}) + "\n")


if __name__ == "__main__":
    main()
