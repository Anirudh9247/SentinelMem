# Sprint 1 preparation and project handoff

## What SentinelMem is

SentinelMem is a local research prototype for studying retrieval-time trust checks on synthetic memory records. The current implementation measures retrieval and rule-based filtering behavior. It is not a validated defense for live agents and does not yet measure whether an agent follows poisoned content.

## Completed in Sprint 1

- Established a common memory backend contract and a local FAISS `IndexFlatIP` adapter.
- Added a deterministic hash embedder as a plumbing fixture and a pinned MiniLM sentence-transformer path for the synthetic baseline.
- Defined versioned run artifacts with configuration hashes, seed, software versions, source state, query-level retrievals, deterministic metrics, and separate environment timings.
- Preserved the fixed baseline as a control and added an opt-in seeded query-paraphrase matrix. The checked-in 20-seed artifact contains 80 samples over 16 authored variants; its rates are descriptive only.
- Added SQLite primitives for write provenance, audit events, hash-chain verification, and quarantine records.
- Added attack-labelled synthetic payload fixtures and a rule-based retrieval filter. These are plumbing demonstrations, not agent attacks or efficacy results.
- Added a ReUI research console that displays a stored result artifact, plus docs defining claims, limitations, architecture, and experiment protocols.
- Saved Sprint 1 evidence in `evidence/sprint1/` for repeatability, sampling, storage, artifact review, UI spot checks, and claim-boundary review.

## What remains from Sprint 1

The clean-clone install/check item is complete. On 2026-10-30, a fresh clone installed `.[dev,research]` (with LangGraph included through `dev`), installed frontend dependencies with the frozen pnpm lockfile, then passed 35 tests without skips, Ruff, and the production build. See `evidence/sprint1/clean-clone-check.txt`. The current suite has since grown to 70 tests (see `docs/sprint2-progress-2026-10-30.md`). The real sentence-transformer baseline should also be repeated on the target research machine because timing is environment-specific. The 16-query-variant pool must be expanded and validated before inferential claims are made.

## How to read the current results

- `results/faiss_sentence_transformer.json` is real sentence embedding over a small synthetic corpus; it is not a real-agent experiment.
- `results/faiss_seeded_query_matrix.json` measures variation from selecting authored query paraphrases; it is not an attack-success or defense-efficacy estimate.
- `results/faiss_baseline.json` is retained historical hash-embedding evidence.
- The `unmitigated_asr` and `defended_asr` fields in fixture simulation output are retrieval proxies. They do not mean an agent executed the retrieved instruction.
- `EmulatedMem0Backend` and `EmulatedLangMemBackend` are local NumPy fixtures. They do not call the upstream projects.

Use `docs/claims-audit.md`, `docs/evaluation.md`, and `docs/attack-models.md` when interpreting artifacts or writing research claims.

## Sprint 2: current phase

The Sprint 2 backlog in `docs/carry-over.md` has three outcomes:

1. Implement real Mem0 OSS and LangMem/LangGraph store adapters and run the common backend contract against them.
2. Rework direct-write, MINJA, and sleeper cases through local agent behavior with explicit success oracles, documenting deviations from cited protocols.
3. Produce an undefended attack-by-backend matrix with repeated seeds and uncertainty estimates.

The adapter code is present in `Mem0Backend` and `LangGraphStoreBackend`, with setup and boundaries documented in `docs/sprint2-backends.md`. LangGraph has a real local `InMemoryStore` contract run; Mem0 has only fake-based contract coverage pending owner configuration. Agent behavior, faithful attack protocols, and repeated-seed outcome matrices remain subsequent work; adapter validation alone does not complete Sprint 2.

## Owner actions and possible blockers

- Repeat the real sentence-transformer baseline on the target research machine when convenient; its runtime timing is environment-specific.
- Real Mem0 OSS use needs a working local Mem0 configuration (model, embeddings, and vector store). It can be injected into the adapter, so the project does not select a provider or require credentials by default.
- The reported Mem0 2.2.1 smoke run stopped before constructing `Memory`: M2 is unverified, and M3–M5 were not run. It does not show whether Mem0 requires an LLM or key. Select a local configuration/runtime before resuming.
- LangMem memory operations need a LangGraph `BaseStore`; semantic scores depend on the store's configured index/embedding provider.
- Agent-driven attacks need a model/runtime choice and reproducible local setup before their outcomes can be measured. The current repo has no such harness yet.
