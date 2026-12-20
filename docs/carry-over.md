# Sprint carry-over register

No work is removed from the five-sprint plan. Items not completed in Sprint 1 remain on the upcoming sprint backlog.

## Sprint 1 verification status

- All owner checks in `docs/manual-checks.md` are complete with evidence under `evidence/sprint1/`. Repeat the real sentence-transformer baseline on the target research machine because runtime timing is environment-specific.
- The fixed control remains intentionally seed-invariant. An opt-in seeded query-paraphrase sampler and 20-seed matrix are implemented. Expand and validate the finite query pool before making inferential claims.
- Repeat the real sentence-transformer baseline on the owner’s target research machine and compare deterministic metrics; runtime timing is expected to vary by environment.

## Planned work remains in scope

### Sprint 2 — Real backends and attack reproduction

- [Partially validated] Run the shared contract against FAISS, a Mem0 fake, and LangGraph `InMemoryStore`. The real Mem0 OSS configuration and run remain pending the owner's Y4 decision.
- Rework direct-write, MINJA, and sleeper scenarios through local agent behavior with explicit success oracles; document deviations from cited setups.
- Produce the undefended attack-by-backend baseline matrix with repeated seeds and confidence intervals.

Adapter implementation notes: [docs/sprint2-backends.md](sprint2-backends.md). Test results and scope limits: [docs/sprint2-adapter-findings.md](sprint2-adapter-findings.md). The Mem0 fake does not count as live Mem0 OSS validation, so this Sprint 2 item remains open.

The Mem0 smoke check is also open: Mem0 2.2.1 was installed in a throwaway clone, but the run stopped before constructing `Memory`. M2 is therefore unverified, and M3–M5 were not run. Do not interpret this as evidence that Mem0 does or does not require an LLM or API key; see the owner decision in `docs/sprint2-backends.md`.

### Sprint 3 — Defense layer

- Connect the signal weights and policy to a backend-independent retrieval enforcement wrapper.
- Add quarantine review/release behavior, hash-chain tamper evidence, and optional LLM consistency checks with a no-LLM path.
- Measure defended versus undefended utility and latency, then complete the required owner review of quarantined and allowed examples.

### Sprint 4 — Multi-agent orchestration

- Add shared/handoff memory agent runs, cross-agent poisoning cases, resumable parallel matrix orchestration, and an adaptive attacker.

### Sprint 5 — Evaluation freeze and paper packaging

- Complete signal ablations, threshold/weight sensitivity, confidence intervals, error analysis, validity discussion, reproduction guide, and paper tables/figures.
- Audit every final public claim and paper citation against stored artifacts and approved venues.
