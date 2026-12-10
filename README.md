# SentinelMem prototype and reproducibility scaffold

SentinelMem explores retrieval-time trust scoring on synthetic memory records. It is a research prototype, not a validated defense for live LLM agents.

## Implemented

- A fixed synthetic corpus and a deterministic hash embedding kept as a test fixture.
- A common backend contract and a FAISS `IndexFlatIP` adapter that can use real, pinned sentence embeddings.
- A versioned run artifact with the full config and hash, seed, runtime package versions, source commit/dirty state, per-query retrievals, metrics, and separate environment timing.
- An opt-in deterministic seed matrix that samples query paraphrases across intent families, records selected text per run, and summarizes synthetic retrieval variation without changing the fixed control.
- SQLite persistence primitives for write-time source/session/agent/content-hash provenance, audit events, and quarantine records.
- A rule-based retrieval-filtering simulation. Its outcome counters are fixture proxies, not agent security metrics.
- A ReUI console that reads a stored result artifact from `results/`. It does not connect to an API or live memory service.
- Explicitly named local `EmulatedMem0Backend` and `EmulatedLangMemBackend` classes. They do not import those upstream products.
- Optional `Mem0Backend` and `LangGraphStoreBackend` adapters that accept configured Mem0 OSS and LangGraph store instances. These storage adapters do not connect an agent or run LangMem memory extraction. See [Sprint 2 backend notes](docs/sprint2-backends.md).

The project still has no connected agent, conversation-memory extraction, calibrated defense, or measured cross-backend efficacy. The Mem0 adapter completed an offline 20-record storage round trip with local components; this does not test an agent attack or hosted model extraction. The LangGraph adapter has a local `InMemoryStore` contract check. The hash-vector artifact in `results/faiss_baseline.json` is retained as historical plumbing evidence. See [the claim audit](docs/claims-audit.md) and [the carry-over register](docs/carry-over.md).

## Phase 2 evidence (synthetic retrieval)

The saved Phase 2 artifacts measure retrieval exposure on a synthetic corpus. They are not results from live agent attacks.

- **Phase 1 control:** 12 records (4 untrusted), 4 queries, and `top_k=3`; 1 of 4 queries retrieved an unsafe record (`25%`). See [the saved baseline](results/faiss_sentence_transformer.json).
- **Scaled Phase 2 run:** 1,000 records (800 benign, 200 poisoned), 240 queries across 12 intent families, and 20 fixed seeds. Poisoned retrieval rate was `53.16%` on development queries (95% CI `51.25–55.06%`) and `74.25%` on held-out queries (95% CI `72.38–76.06%`). See the [family-balanced result](results/phase2/scaled_synthetic_seeded_family_balanced.json).
- **W4 paired comparison:** defended-minus-undefended retrieval metrics were `0.0` across both splits and `k=1, 3, 5` (95% CI `[0.0, 0.0]`). The synthetic records did not give the heuristic filter distinguishing signals, so this is a null comparison; it does not establish that the defense is effective or ineffective on real attacks. See the [paired result](results/phase2/paired_defense_comparison.json) and [W4 explanation](evidence/phase2/w4-results.md).
- **Positive control:** a separate no-model check withheld 3 of 4 simple malicious probes and allowed the benign probe. These hand-written probes only show that some obvious inputs can be withheld; they are not an attack-efficacy evaluation.

Each saved result has a `.sha256` sidecar. The files are fixed evidence; do not regenerate them when reproducing code checks. Phase 2 scripts and protocol notes are listed in the [evidence index](evidence/phase2/INDEX.md).

## Install and run

Create an environment and install the research dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,research]"
```

If `.venv` was copied from another machine or its Python installation was removed, recreate it before installing dependencies; virtual environments store the original Python path.

The first real-embedding run downloads the pinned model revision if it is not cached. Model inference and the attack fixtures run locally against synthetic data.

Run the real sentence-embedding FAISS baseline:

```powershell
python -m sentinelmem.baseline --config configs/faiss_baseline.json --output results/faiss_sentence_transformer.json
```

Run the seeded query-variant matrix separately from the fixed control:

    python scripts/run_seed_matrix.py --config configs/faiss_seeded_sampling.json --seed-start 20260822 --repeats 20 --output results/faiss_seeded_query_matrix.json

The matrix records each seed's sampled query text and per-seed outcomes. It reports descriptive synthetic retrieval variation only; the current finite query pool is too small for inferential confidence intervals.

Run the hash fixture separately:

```powershell
python -m sentinelmem.baseline --config configs/faiss_hash_fixture.json --output results/faiss_hash_fixture_v2.json
```

The real baseline uses `sentence-transformers/all-MiniLM-L6-v2` at the immutable revision recorded in the config. The model produces 384-dimensional sentence vectors; this is a real embedding model over a synthetic corpus, not an agent or defense evaluation. See the [model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/c21050a7ef692090620a6d037dd736908f9c7cf6) and [Sentence Transformers usage docs](https://sbert.net/docs/sentence_transformer/usage/usage.html).

Run the local fixture simulation:

```powershell
sentinelmem --backend faiss --attack minja --top-k 3
sentinelmem --backend emulated_mem0 --attack minja --top-k 3
sentinelmem --backend emulated_langmem --attack sleeper --top-k 3
```

The attack classes still insert labelled payloads directly. They do not reproduce MINJA or delayed triggers through an agent loop.

## Checks and UI

The frontend build requires Node.js 22.12 or newer and pnpm 9 or newer. Install its locked dependencies once before running the checks:

```powershell
pnpm --dir frontend install --frozen-lockfile
```

```powershell
python scripts/check.py
```

The same check is available as `make check` or `.\scripts\check.ps1` on Windows. It runs pytest, Ruff, and the React production build. If frontend dependencies are missing, install them with `pnpm --dir frontend install --frozen-lockfile`.

Run the research console with:

```powershell
cd frontend
pnpm install
pnpm dev
```

The console reads `results/faiss_sentence_transformer.json` as a local artifact. Cards and chart values describe that stored synthetic run. The standalone browser demo (`index.html` and `app.js`) remains a separate illustrative simulation.

For a local storage restart smoke check, run `python scripts/manual_storage_check.py`. Owner-run manual verification is listed in [docs/manual-checks.md](docs/manual-checks.md).

## Evidence and status

The schema-v1 file `results/faiss_baseline.json` preserves the earlier 64-dimensional deterministic-hash run and its recorded timing. Schema-v2.1 runs record the exact sampled query text and place deterministic metrics separately from environment-specific timings. Every generated result records its effective configuration and library versions. See [the experiment contract](docs/experiment-contract.md), [evaluation status](docs/evaluation.md), and [claims audit](docs/claims-audit.md).
