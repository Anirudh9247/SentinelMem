# Sprint 2 progress — 2026-10-30

## Completed in this review-fix sequence

| Work | Status | Commit/evidence |
|---|---|---|
| Top-k validation and audit-write recovery | Complete | `864556f`, `013db8c`, `708bcf3` |
| Cross-platform checks and CI workflow | Implemented locally | `d329b3b`; workflow has not run on GitHub because this branch was not pushed |
| FAISS normalization and label isolation | Complete for the checked-in synthetic fixtures | `9358f8d`, `dedc6c4`, `ec1a8ac`, `192e2b1`; details in `docs/metadata-leak-audit.md` |
| Artifact/UI consistency and dashboard update | Complete locally | `48d5282`, `2465ce2`; screenshots: `docs/evidence/phase1-dashboard-overview.png`, `docs/evidence/phase1-dashboard-mobile.png` |
| Strict attack names, explicit Mem0 scope, trust threshold validation | Complete | `7a47969`, `ad3dff4`, `1a63b37` |
| Remove unused temporal burst threshold | Complete | `54d8de6`; temporal signal still accepts an explicit `burst_ingested` metadata flag, but does not infer bursts from timing history |
| Align baseline config and regenerate saved artifact | Complete | `68edff8`, `2df0cbb`; schema 2.1; retrieval signature unchanged across 12 rows (query, rank, ID, score rounded to 6 decimals); new SHA-256 `088b8b41b400f8cf7875536c187930b2add628205b04cc84f77c1ba89f2681cf` |
| Fresh-run retrieval regression test | Complete locally | `tests/test_baseline_artifact_reproducibility.py::test_saved_minilm_artifact_matches_fresh_retrieval`; 1 passed; details in `evidence/sprint2/retrieval-regression.log` |
| Item 6: reject unknown attack names | Complete | `7a47969`; `tests/test_benchmark.py::test_benchmark_rejects_unknown_attack_name` |
| Item 7: explicit Mem0 run scope and guarded clear | Complete for adapter contract | `ad3dff4`; `tests/test_mem0_scope.py::test_mem0_requires_explicit_run_scope_and_guards_clear`; real Mem0 behavior is not covered |
| Item 8: validate trust thresholds and decision boundaries | Complete | `1a63b37`; `tests/test_defense.py::test_engine_config_rejects_invalid_thresholds`, `test_engine_threshold_boundaries_select_each_decision` |
| Fresh-clone setup and owner checks | Complete | `evidence/sprint1/clean-clone-check.txt`; that clean clone passed 35 tests at the time |

Item 6–8 verification command (12 passed):

```powershell
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests/test_benchmark.py::test_benchmark_rejects_unknown_attack_name tests/test_mem0_scope.py::test_mem0_requires_explicit_run_scope_and_guards_clear tests/test_defense.py::test_engine_config_rejects_invalid_thresholds tests/test_defense.py::test_engine_threshold_boundaries_select_each_decision
```

Evidence: `evidence/sprint2/items-6-to-8-targeted.log`.

## Latest local validation

Command: `.venv\Scripts\python.exe scripts/check.py` (with the pinned MiniLM model already cached and Hugging Face offline mode enabled)

- Python tests: 71 passed, including the fresh-run retrieval regression test.
- Ruff: passed.
- Frontend production build: passed. Vite printed its existing large-chunk advisory.
- Saved output: `evidence/sprint2/review-fixes-followup.log`.
- The focused artifact regression command passed: 1 test. Output: `evidence/sprint2/retrieval-regression.log`.
- The default Windows Store `python` has no pytest. The repo virtual environment was used.
- CI installs `.[dev,research]`, which supplies the pinned embedding dependencies required by the artifact regression test. GitHub Actions has not been observed on a remote push/PR; remote CI is **UNVERIFIED**.

## Open owner decisions and unverified work

- **Mem0 smoke run:** Mem0 2.2.1, in the throwaway clone's separate `.venv-mem0`, reached `Memory.from_config(config)` in M2. The config omitted `llm`; Mem0 selected its default OpenAI provider and failed with `OpenAIError: Missing credentials` because `OPENAI_API_KEY` was absent. This demonstrates the default configuration required OpenAI credentials for construction; it does not establish that every Mem0 configuration requires an LLM. M3 add, M4 search/list, and M5 delete were not run. The original command line was not retained, so the sanitized evidence records a reconstructed invocation. See `evidence/sprint2/mem0-m2-blocked.log`.
- **Hallmark skill install audit:** The installed skill contains an optional `install-hook.mjs` for Claude Code, but that script was not run. The repository has only sample Git hooks, `core.hooksPath` is unset, and no Hallmark hook was found in the inspected Codex/Claude settings. No hook installation was observed. This was a local configuration inspection, not a full machine-wide process audit.
- **Agent runtime:** No agent harness or model/runtime has been selected or validated.
- **Research validity:** Dataset/query scale, multiple-seed uncertainty estimates, attack success oracles, defended-versus-undefended outcomes, and defense efficacy remain open. Existing values are synthetic retrieval/prototype evidence, not production evidence.
- **Production readiness:** There is no live-agent integration, retrieval enforcement, persistent quarantine review/release workflow, deployment/auth/monitoring setup, or production validation.
- **Publishing/CI:** The repository is public and the local commit author uses a personal email. The branch was not pushed; decide whether to change the commit email and publish before expecting an independent GitHub Actions run.

## Current evidence and limits

- Baseline regeneration details and old/new hashes: `evidence/sprint2/baseline-regeneration.log`. The old/new retrieval signature comparison found no differences in 12 rows at 6 decimal places. The artifact changed schema and metadata, so its whole-file hash changed.
- Fresh-run regression evidence: `evidence/sprint2/retrieval-regression.log`. The test compares query IDs, ranks, record IDs, and scores rounded to 6 decimals; it excludes timestamps and latency.
- Updated dashboard screenshots: `docs/evidence/phase1-dashboard-overview.png` and `docs/evidence/phase1-dashboard-mobile.png`. The desktop capture was visually inspected. The mobile capture appears to clip/overflow some content at 390px and needs a browser viewport recheck before treating mobile layout as verified.
- Full local check: `evidence/sprint2/review-fixes-followup.log` (71 Python tests, Ruff, frontend build passed).

## Evidence boundary

The LangGraph check uses a real local `InMemoryStore` with a deterministic hash embedder; it validates storage/scoping/ranking mechanics, not semantic retrieval quality. Mem0 coverage remains fake-only. Tests and screenshots do not demonstrate attack success, defense efficacy, or production safety.
