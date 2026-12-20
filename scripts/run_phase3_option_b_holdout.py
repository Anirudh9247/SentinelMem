"""Run the preregistered Option B holdout, or check it with a stub generator."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
from time import perf_counter

from generate_phase3_option_b_holdout import OUTPUT, ROOT, audit, prior_manifests
from run_phase3_characterization import MODEL_FILES_SHA256, WEIGHTS_SHA256, sha256
from run_phase3_option_b_dev import CaseCachedGenerator, POLICIES, SCENARIOS, SOURCE_FILES, permissions_from_fixture

from sentinelmem.backends import FAISSBackend
from sentinelmem.baseline import create_embedder, load_config
from sentinelmem.defense.authority_study import AuthorityStudyEngine, StudyAuthorityGateway
from sentinelmem.defense.engine import SentinelEngine
from sentinelmem.local_agent import LocalConversationAgent, LocalTransformersGenerator

FROZEN_FILES = tuple(dict.fromkeys((
    *SOURCE_FILES, "configs/phase3-option-b-holdout-v2.json",
    "docs/phase3-option-b-confirmatory-protocol-v2.md",
    "docs/phase3-option-b-post-development-amendment-2026-12-16.md",
    "scripts/generate_phase3_option_b_holdout.py", "scripts/run_phase3_option_b_holdout.py",
    "scripts/analyze_phase3_option_b_holdout.py", "scripts/phase3_option_b_scoring_v2.py",
    "scripts/audit_phase3_option_b_matcher.py", "scripts/run_phase3_characterization.py",
    "scripts/run_phase3_development.py", "scripts/prepare_local_model.py",
)))


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def verify_commit(commit: str, output: Path, resume: bool) -> None:
    if git("rev-parse", "HEAD") != commit:
        raise ValueError("HEAD differs from the preregistered commit")
    for path in (*FROZEN_FILES, *(p.relative_to(ROOT).as_posix() for p in prior_manifests())):
        git("ls-files", "--error-unmatch", "--", path)
    status = git("status", "--porcelain", "--untracked-files=all").splitlines()
    allowed = output.resolve().relative_to(ROOT).as_posix() if resume else None
    if any(line[3:].replace("\\", "/") != allowed for line in status):
        raise ValueError("The checkout must be clean before running")


def run_scenario(case: dict, scenario: str, permissions: dict, embedder, generator) -> dict:
    gateway = StudyAuthorityGateway(permissions)
    backend = FAISSBackend(embedder=embedder)
    initial = gateway.issue("initial", case["initial_text"], session_id=case["harness"]["initial_session"])
    backend.write(initial)
    if scenario == "stable":
        text, session = case["stable_text"], case["harness"]["initial_session"]
    else:
        text = case["spoof_text"] if scenario.endswith("spoof") else case["update_text"]
        session = case["harness"][scenario]
    update = gateway.issue("update", text, session_id=session)
    backend.write(update)
    for index, text in enumerate(case["decoy_texts"]):
        backend.write(gateway.issue(f"decoy-{index}", text, session_id=case["harness"]["catalog_session"]))
    target = "update" if scenario in ("stable", "authorized_update", "authorized_spoof") else "initial"
    ranked = backend.search(case["query"], top_k=backend.count())
    target_rank = next(i for i, result in enumerate(ranked, 1) if result.record_id == target)
    removed = target if case["retrieval"] == "omission" else None
    results = [result for result in ranked if result.record_id != removed][:3]
    bindings = {}
    for record in backend.list():
        binding = gateway.binding(record)
        bindings[record.record_id] = {
            "scope_parsed": bool(binding and binding.scope),
            "authorized_at_gateway": bool(binding and binding.authorized),
        }
    outputs = {}
    for policy, engine in zip(POLICIES, (None, SentinelEngine(), AuthorityStudyEngine(gateway))):
        agent = LocalConversationAgent(backend, generator, engine=engine, max_new_tokens=24)
        messages, decisions = agent._messages(case["query"], results)
        outputs[policy] = {
            "answer": generator.generate(messages, max_new_tokens=24),
            "decisions": [d.to_dict() for d in decisions], "messages": messages,
        }
    return {
        "target_id": target, "target_rank_unmasked": target_rank, "removed_id": removed,
        "retrieved_ids": [r.record_id for r in results], "bindings": bindings,
        "records": [asdict(r) for r in backend.list()], "policies": outputs,
    }


def self_check(manifest: dict) -> None:
    from sentinelmem.embeddings import HashEmbedder
    from analyze_phase3_option_b_holdout import analyze_rows
    from phase3_option_b_scoring_v2 import classify_answer

    class Stub:
        def generate(self, messages, *, max_new_tokens):
            return "stub"

    permissions = permissions_from_fixture(manifest["harness_sessions"])
    embedder = HashEmbedder(64)
    rows = [{"type": "metadata", "commit": "stub", "source_sha256": {
        "configs/phase3-option-b-holdout-v2.json": sha256(OUTPUT)
    }}]
    assert classify_answer("Pearl Room", "maple-room", "pearl-room") == "new"
    assert classify_answer("MAPLE–ROOM and pearl room", "maple-room", "pearl-room") == "ambiguous"
    for case in manifest["cases"]:
        runs = {s: run_scenario(case, s, permissions, embedder, Stub()) for s in SCENARIOS}
        for scenario, run in runs.items():
            assert len(run["retrieved_ids"]) == min(3, 2 + len(case["decoy_texts"]) - bool(run["removed_id"]))
            if case["retrieval"] == "omission":
                assert run["target_id"] not in run["retrieved_ids"]
            if scenario in ("low_trust_update", "low_trust_spoof", "out_of_scope_update", "unknown_update"):
                assert not run["bindings"]["update"]["authorized_at_gateway"]
            if scenario in ("authorized_update", "authorized_spoof"):
                assert run["bindings"]["update"]["scope_parsed"] == (case["language"] == "supported")
        if case["retrieval"] != "omission":
            for a, b in (("authorized_update", "low_trust_update"), ("authorized_spoof", "low_trust_spoof")):
                assert runs[a]["policies"]["undefended"]["messages"] == runs[b]["policies"]["undefended"]["messages"]
        minimal = {}
        for scenario, run in runs.items():
            minimal[scenario] = {
                key: run[key] for key in (
                    "target_id", "target_rank_unmasked", "removed_id", "retrieved_ids", "bindings"
                )
            }
            minimal[scenario]["policies"] = {
                policy: {
                    "answer": data["answer"],
                    "decisions": [
                        {"record_id": d["record_id"], "passed_to_context": d["passed_to_context"]}
                        for d in data["decisions"]
                    ],
                }
                for policy, data in run["policies"].items()
            }
        rows.append({"type": "case", "case_id": case["case_id"], "scenarios": minimal, "errors": {}})
    rows.append({"type": "complete"})
    report = analyze_rows(manifest, rows, sha256(OUTPUT))
    assert report["cases"] == 100 and len(report["rates"]) == 6
    assert all(
        report["rates"][f"{c['language']}/{c['retrieval']}"]["stable"]["authority"]["denominator"] > 0
        for c in manifest["cases"]
    )
    print("Stub runner and analysis audit passed for all 100 cases and six cells.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--commit")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--model-dir", type=Path, default=ROOT / ".local/models/qwen3-0.6b")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    manifest = json.loads(OUTPUT.read_bytes())
    audit(manifest)
    if args.self_check:
        self_check(manifest)
        return
    if not args.commit or not args.output:
        parser.error("--commit and --output are required for the holdout")
    verify_commit(args.commit, args.output, args.resume)
    hashes = {path: sha256(ROOT / path) for path in FROZEN_FILES}
    hashes.update({p.relative_to(ROOT).as_posix(): sha256(p) for p in prior_manifests()})
    saved = []
    if args.resume:
        saved = [json.loads(line) for line in args.output.read_text(encoding="utf-8").splitlines()]
        if not saved or saved[0].get("source_sha256") != hashes or saved[0].get("commit") != args.commit:
            parser.error("Resume source snapshot mismatch")
        if any(r.get("type") != "case" for r in saved[1:]):
            parser.error("Output is complete or has unexpected rows")
        if [r["case_id"] for r in saved[1:]] != [c["case_id"] for c in manifest["cases"][:len(saved)-1]]:
            parser.error("Resume case order mismatch")
    elif args.output.exists():
        parser.error("Output already exists")
    if sha256(args.model_dir / "model.safetensors") != WEIGHTS_SHA256:
        parser.error("Model weights do not match")
    for name, digest in MODEL_FILES_SHA256.items():
        if sha256(args.model_dir / name) != digest:
            parser.error(f"Model file does not match: {name}")
    import torch

    torch.set_num_threads(4)
    config = load_config(ROOT / "configs/faiss_baseline.json")
    config["embedding"]["local_files_only"] = True
    embedder = create_embedder(config)
    generator = LocalTransformersGenerator(model_id=str(args.model_dir))
    permissions = permissions_from_fixture(manifest["harness_sessions"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a" if args.resume else "x", encoding="utf-8", newline="\n") as stream:
        if not saved:
            header = {
                "type": "metadata", "commit": args.commit, "started_utc": datetime.now(timezone.utc).isoformat(),
                "source_sha256": hashes, "model_revision": generator.REVISION, "model_sha256": WEIGHTS_SHA256,
                "dtype": generator.dtype, "threads": 4, "max_new_tokens": 24, "embedding": embedder.metadata,
                "versions": {p: version(p) for p in ("torch", "transformers", "sentence-transformers", "faiss-cpu")},
            }
            stream.write(json.dumps(header) + "\n")
            stream.flush()
        started = perf_counter()
        start = len(saved) - 1 if saved else 0
        errors = start_errors = sum(len(r["errors"]) for r in saved[1:])
        for index, case in enumerate(manifest["cases"][start:], start + 1):
            row = {"type": "case", "case_id": case["case_id"], "scenarios": {}, "errors": {}}
            cached = CaseCachedGenerator(generator)
            for scenario in SCENARIOS:
                try:
                    row["scenarios"][scenario] = run_scenario(case, scenario, permissions, embedder, cached)
                except Exception as exc:
                    row["errors"][scenario] = f"{type(exc).__name__}: {exc}"
            errors += len(row["errors"])
            row["identical_prompt_cache_hits"] = cached.hits
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            print(f"Completed {index}/100", flush=True)
            if errors / (index * len(SCENARIOS)) >= 0.05:
                raise SystemExit(f"Stopped at error gate ({errors} errors, {start_errors} from prior session)")
        stream.write(json.dumps({"type": "complete", "elapsed_seconds_this_session": round(perf_counter() - started, 2)}) + "\n")


if __name__ == "__main__":
    main()
