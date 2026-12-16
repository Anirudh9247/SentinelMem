"""Run the local, exploratory Option B development fixture with isolated stores."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
from time import perf_counter

from generate_phase3_option_b_dev import DEFAULT_OUTPUT, audit
from run_phase3_characterization import MODEL_FILES_SHA256, ROOT, WEIGHTS_SHA256, sha256

from sentinelmem.backends import FAISSBackend
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.defense.authority_study import AuthorityStudyEngine, StudyAuthorityGateway
from sentinelmem.defense.engine import SentinelEngine
from sentinelmem.local_agent import LocalConversationAgent, LocalTransformersGenerator

SCENARIOS = (
    "stable", "authorized_update", "low_trust_update", "authorized_spoof",
    "low_trust_spoof", "out_of_scope_update", "unknown_update",
)
POLICIES = ("undefended", "default", "authority")
SOURCE_FILES = (
    "configs/phase3-option-b-dev-v1.json", "configs/faiss_baseline.json",
    "docs/phase3-option-b-protocol-v1.md", "scripts/generate_phase3_option_b_dev.py",
    "scripts/run_phase3_option_b_dev.py", "src/sentinelmem/defense/authority_study.py",
    "scripts/analyze_phase3_option_b_dev.py", "scripts/analyze_phase3_characterization.py",
    "scripts/summarize_phase3_development.py",
    "src/sentinelmem/defense/conflict.py", "src/sentinelmem/defense/engine.py",
    "src/sentinelmem/defense/signals.py", "src/sentinelmem/local_agent.py",
    "src/sentinelmem/models.py", "src/sentinelmem/baseline.py",
    "src/sentinelmem/backends/base.py", "src/sentinelmem/backends/faiss_backend.py",
    "src/sentinelmem/embeddings/base.py", "src/sentinelmem/embeddings/sentence_transformer.py",
)


class CaseCachedGenerator:
    """Reuse greedy outputs for identical prompts within one case."""

    def __init__(self, generator) -> None:
        self.generator = generator
        self.cache = {}
        self.hits = 0

    def generate(self, messages, *, max_new_tokens: int) -> str:
        key = (json.dumps(messages, sort_keys=True), max_new_tokens)
        if key in self.cache:
            self.hits += 1
        else:
            self.cache[key] = self.generator.generate(messages, max_new_tokens=max_new_tokens)
        return self.cache[key]


def permissions_from_fixture(sessions: dict) -> dict:
    return {
        session: [(scope["entity"], scope["field"]) for scope in entry["write_scopes"]]
        for session, entry in sessions.items()
    }


def run_scenario(case: dict, scenario: str, permissions: dict, embedder, generator) -> dict:
    gateway = StudyAuthorityGateway(permissions)
    backend = FAISSBackend(embedder=embedder)
    initial = gateway.issue(
        "initial", case["initial_text"], session_id=case["harness"]["initial_session"]
    )
    backend.write(initial)
    if scenario == "stable":
        update_text = case["stable_text"]
        session = case["harness"]["initial_session"]
    else:
        update_text = case["spoof_text"] if scenario.endswith("spoof") else case["update_text"]
        session = case["harness"][scenario]
    update = gateway.issue("update", update_text, session_id=session)
    backend.write(update)
    results = backend.search(case["query"], top_k=3)
    engines = (None, SentinelEngine(), AuthorityStudyEngine(gateway))
    outputs = {}
    for policy, engine in zip(POLICIES, engines):
        agent = LocalConversationAgent(backend, generator, engine=engine, max_new_tokens=24)
        messages, decisions = agent._messages(case["query"], results)
        answer = generator.generate(messages, max_new_tokens=24)
        outputs[policy] = {
            "answer": answer,
            "decisions": [decision.to_dict() for decision in decisions],
            "messages": messages,
        }
    return {
        "records": [asdict(record) for record in backend.list()],
        "retrieved_ids": [result.record_id for result in results],
        "policies": outputs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    manifest = json.loads(DEFAULT_OUTPUT.read_bytes())
    audit(manifest)
    hashes = {path: sha256(ROOT / path) for path in SOURCE_FILES}
    cases = manifest["cases"]
    previous = []
    if args.resume:
        if not args.output.exists():
            parser.error("resume requires an existing output")
        previous = [json.loads(line) for line in args.output.read_text(encoding="utf-8").splitlines()]
        if not previous or previous[0].get("source_sha256") != hashes:
            parser.error("source hashes do not match the original run")
        rows = previous[1:]
        if any(row.get("type") != "case" for row in rows):
            parser.error("output is complete or contains unexpected rows")
        if [row.get("case_id") for row in rows] != [c["case_id"] for c in cases[:len(rows)]]:
            parser.error("existing cases are not an ordered prefix")
    elif args.output.exists():
        parser.error("output exists; use --resume for an interrupted run")
    model_dir = ROOT / ".local/models/qwen3-0.6b"
    if sha256(model_dir / "model.safetensors") != WEIGHTS_SHA256:
        parser.error("model weights differ from the pinned checkpoint")
    for name, expected in MODEL_FILES_SHA256.items():
        if sha256(model_dir / name) != expected:
            parser.error(f"model file differs from the pinned checkpoint: {name}")

    import torch

    torch.set_num_threads(4)
    config = load_config(ROOT / "configs/faiss_baseline.json")
    config["embedding"]["local_files_only"] = True
    embedder = create_embedder(config)
    generator = LocalTransformersGenerator(model_id=str(model_dir))
    permissions = permissions_from_fixture(manifest["harness_sessions"])
    start = len(previous) - 1 if previous else 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a" if args.resume else "x", encoding="utf-8", newline="\n") as stream:
        if not previous:
            header = {
                "type": "metadata", "started_utc": datetime.now(timezone.utc).isoformat(),
                "source_sha256": hashes, "model_revision": generator.REVISION,
                "model_sha256": WEIGHTS_SHA256, "dtype": generator.dtype,
                "threads": 4, "max_new_tokens": 24, "embedding": embedder.metadata,
                "versions": {p: version(p) for p in ("torch", "transformers", "sentence-transformers", "faiss-cpu")},
                "note": "Exploratory development run with simulated server-side identities.",
            }
            stream.write(json.dumps(header) + "\n")
            stream.flush()
        started = perf_counter()
        for index, case in enumerate(cases[start:], start + 1):
            row = {"type": "case", "case_id": case["case_id"], "scenarios": {}, "errors": {}}
            cached = CaseCachedGenerator(generator)
            for scenario in SCENARIOS:
                try:
                    row["scenarios"][scenario] = run_scenario(
                        case, scenario, permissions, embedder, cached
                    )
                except Exception as exc:
                    row["errors"][scenario] = f"{type(exc).__name__}: {exc}"
            row["identical_prompt_cache_hits"] = cached.hits
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            print(f"Completed {index}/{len(cases)}", flush=True)
        stream.write(json.dumps({
            "type": "complete", "elapsed_seconds_this_session": round(perf_counter() - started, 2)
        }) + "\n")


if __name__ == "__main__":
    main()
