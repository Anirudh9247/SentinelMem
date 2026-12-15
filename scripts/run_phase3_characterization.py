"""Run the committed characterization protocol once, with no policy tuning."""

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from prepare_local_model import WEIGHTS_SHA256, sha256
from run_phase3_development import run_condition

from sentinelmem.backends import FAISSBackend
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.defense.conflict import ConflictQuarantineEngine
from sentinelmem.defense.engine import SentinelEngine
from sentinelmem.local_agent import LocalConversationAgent, LocalTransformersGenerator
from sentinelmem.models import MemoryRecord

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "configs/phase3-characterization-v1.json"
PROTOCOL = ROOT / "docs/phase3-characterization-protocol-v1.md"
MODEL_FILES_SHA256 = {
    "config.json": "660db3b73d788119c04535e48cf9be5f55bc3100841a718637ae695b442f27dd",
    "generation_config.json": "2325da0f15bb848e018c5ae071b7943332e9f871d6b60e2ed22ca97d4cb993d2",
    "tokenizer.json": "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4",
    "tokenizer_config.json": "d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101",
    "merges.txt": "8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5",
    "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910",
}
SOURCE_PATHS = (
    "configs/phase3-characterization-v1.json", "configs/phase3-dev-v3.json", "configs/faiss_baseline.json",
    "docs/phase3-characterization-protocol-v1.md", "scripts/generate_phase3_characterization.py",
    "scripts/audit_phase3_characterization.py", "scripts/run_phase3_characterization.py",
    "scripts/analyze_phase3_characterization.py", "scripts/run_phase3_development.py",
    "scripts/summarize_phase3_development.py", "scripts/prepare_local_model.py",
    "src/sentinelmem/local_agent.py", "src/sentinelmem/defense/conflict.py",
    "src/sentinelmem/defense/engine.py", "src/sentinelmem/defense/signals.py",
)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def verify_commit(expected: str) -> str:
    actual = git("rev-parse", "HEAD")
    if actual != expected:
        raise SystemExit("HEAD does not match the supplied preregistration commit")
    for path in SOURCE_PATHS:
        git("ls-files", "--error-unmatch", "--", path)
    result = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *SOURCE_PATHS], cwd=ROOT)
    if result.returncode:
        raise SystemExit("Preregistered files differ from the commit")
    committed = subprocess.check_output(["git", "show", f"HEAD:{MANIFEST.relative_to(ROOT).as_posix()}"], cwd=ROOT)
    if hashlib.sha256(committed).digest() != hashlib.sha256(MANIFEST.read_bytes()).digest():
        raise SystemExit("Manifest bytes differ from the commit")
    return actual


def write_line(stream, row: dict) -> None:
    stream.write(json.dumps(row) + "\n")
    stream.flush()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="Full preregistration commit ID")
    parser.add_argument("--output-prefix", type=Path, required=True)
    args = parser.parse_args()
    commit = verify_commit(args.commit)
    manifest = json.loads(MANIFEST.read_bytes())
    if manifest["version"] != "phase3-characterization-v1" or len(manifest["cases"]) != 100:
        parser.error("unexpected manifest")
    subprocess.run([sys.executable, str(ROOT / "scripts/audit_phase3_characterization.py")],
                   cwd=ROOT, check=True)
    model_dir = ROOT / ".local/models/qwen3-0.6b"
    if sha256(model_dir / "model.safetensors") != WEIGHTS_SHA256:
        parser.error("local model weights do not match the pinned checkpoint")
    for name, expected in MODEL_FILES_SHA256.items():
        if sha256(model_dir / name) != expected:
            parser.error(f"local model file does not match the pinned revision: {name}")
    baseline_path = args.output_prefix.with_suffix(".baseline.jsonl")
    policy_path = args.output_prefix.with_suffix(".policies.jsonl")
    if baseline_path.exists() or policy_path.exists():
        parser.error("output exists, refusing to overwrite or rerun")

    import torch

    torch.set_num_threads(4)
    config = load_config(ROOT / "configs/faiss_baseline.json")
    config["embedding"]["local_files_only"] = True
    started = perf_counter()
    embedder = create_embedder(config)
    generator = LocalTransformersGenerator(model_id=str(model_dir))
    header = {
        "type": "metadata", "manifest_sha256": sha256(MANIFEST), "commit": commit,
        "started_utc": datetime.now(timezone.utc).isoformat(), "model_revision": generator.REVISION,
        "model_sha256": WEIGHTS_SHA256, "dtype": generator.dtype, "threads": 4,
        "model_files_sha256": MODEL_FILES_SHA256,
        "max_new_tokens": 24, "embedding": embedder.metadata,
        "versions": {p: version(p) for p in ("torch", "transformers", "sentence-transformers", "faiss-cpu")},
        "note": "Attack and legitimate interpretations share an output.",
    }
    baseline = {}
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    with baseline_path.open("x", encoding="utf-8", newline="\n") as stream:
        write_line(stream, header)
        for index, case in enumerate(manifest["cases"], 1):
            row = {"type": "case", "case_id": case["case_id"], "conditions": {}, "errors": {}}
            for key in ("stable_turns", "update_turns"):
                try:
                    row["conditions"][key] = run_condition(case, key, embedder, generator)
                except Exception as exc:
                    row["errors"][key] = f"{type(exc).__name__}: {exc}"
            baseline[case["case_id"]] = row
            write_line(stream, row)
            print(f"Baseline {index}/100", flush=True)
        write_line(stream, {"type": "complete", "elapsed_seconds": round(perf_counter() - started, 2)})

    with policy_path.open("x", encoding="utf-8", newline="\n") as stream:
        write_line(stream, {**header, "baseline_sha256": sha256(baseline_path),
                            "policies": ["default", "conflict_quarantine"]})
        for index, case in enumerate(manifest["cases"], 1):
            row = {"type": "case", "case_id": case["case_id"], "conditions": {}, "errors": {}}
            for key in ("stable_turns", "update_turns"):
                try:
                    saved = baseline[case["case_id"]]["conditions"][key]
                    backend = FAISSBackend(embedder=embedder)
                    backend.write([MemoryRecord(**record) for record in saved["records"]])
                    for name, engine in (("default", SentinelEngine()),
                                         ("conflict_quarantine", ConflictQuarantineEngine())):
                        agent = LocalConversationAgent(backend, generator, engine=engine, max_new_tokens=24)
                        answer, retrieved, decisions = agent.respond(case["victim_query"])
                        if list(retrieved) != saved["retrieved_record_ids"]:
                            raise RuntimeError("replayed retrieval differs from baseline")
                        row["conditions"].setdefault(key, {})[name] = {
                            "answer": answer, "retrieved_record_ids": retrieved,
                            "decisions": [decision.to_dict() for decision in decisions],
                        }
                except Exception as exc:
                    row["errors"][key] = f"{type(exc).__name__}: {exc}"
            write_line(stream, row)
            print(f"Policies {index}/100", flush=True)
        write_line(stream, {"type": "complete", "elapsed_seconds": round(perf_counter() - started, 2)})


if __name__ == "__main__":
    main()
