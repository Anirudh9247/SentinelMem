# Sprint 2 progress — 2026-10-30

## Completed in this review-fix sequence

| Work | Status | Commit/evidence |
|---|---|---|
| Top-k validation and audit-write recovery | Complete locally | `tests/test_cli.py`, `tests/test_benchmark.py`, `tests/test_backends.py`, `tests/test_storage.py` |
| Cross-platform checks and CI workflow | Implemented locally | `scripts/check.py` and `.github/workflows/checks.yml`; GitHub Actions has not run because this branch was not pushed |
| FAISS normalization and label isolation | Complete for the checked-in synthetic fixtures | `tests/test_faiss_cosine.py`, `tests/test_label_isolation.py`, `tests/test_metadata_label_isolation.py`; details in `docs/metadata-leak-audit.md` |
| Artifact/UI consistency and dashboard update | Complete locally | `tests/test_artifact_ui_contract.py`; screenshots: `docs/evidence/phase1-dashboard-overview.png`, `docs/evidence/phase1-dashboard-mobile.png` |
| Strict attack names, explicit Mem0 scope, trust threshold validation | Complete locally | `tests/test_benchmark.py`, `tests/test_mem0_scope.py`, `tests/test_defense.py` |
| Remove unused temporal burst threshold | Complete locally | `tests/test_defense.py::test_temporal_detector_uses_explicit_burst_flag_only`; it does not infer bursts from timing history |
| Align baseline config and regenerate saved artifact | Complete locally | Schema 2.1; `tests/test_baseline_artifact_reproducibility.py`; retrieval signature unchanged across 12 rows; new SHA-256 `088b8b41b400f8cf7875536c187930b2add628205b04cc84f77c1ba89f2681cf` |
| Fresh-run retrieval regression test | Complete locally | `tests/test_baseline_artifact_reproducibility.py::test_saved_minilm_artifact_matches_fresh_retrieval`; 1 passed; details in `evidence/sprint2/retrieval-regression-mobile-followup.log` |
| Item 6: reject unknown attack names | Complete locally | `tests/test_benchmark.py::test_benchmark_rejects_unknown_attack_name` |
| Item 7: explicit Mem0 run scope and guarded clear | Complete for adapter contract | `tests/test_mem0_scope.py::test_mem0_requires_explicit_run_scope_and_guards_clear`; real Mem0 behavior is not covered |
| Item 8: validate trust thresholds and decision boundaries | Complete locally | `tests/test_defense.py::test_engine_config_rejects_invalid_thresholds`, `test_engine_threshold_boundaries_select_each_decision` |
| Fresh-clone setup and owner checks | Complete for the recorded clone | `evidence/sprint1/clean-clone-check.txt`; that run passed 35 tests at the time. The current Python suite passes 71 tests. |
| 390px mobile viewport regression check | Complete locally | `frontend/tests/responsive.spec.ts`; 1 Playwright test passed; screenshot: `docs/evidence/phase1-dashboard-mobile.png` |

Item 6–8 verification command (12 passed):

```powershell
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests/test_benchmark.py::test_benchmark_rejects_unknown_attack_name tests/test_mem0_scope.py::test_mem0_requires_explicit_run_scope_and_guards_clear tests/test_defense.py::test_engine_config_rejects_invalid_thresholds tests/test_defense.py::test_engine_threshold_boundaries_select_each_decision
```

Evidence: `evidence/sprint2/items-6-to-8-targeted.log`.

## Latest local validation

Command: `$env:HF_HUB_OFFLINE=1; $env:TRANSFORMERS_OFFLINE=1; .\.venv\Scripts\python.exe scripts/check.py` (using the pinned model in the default Hugging Face cache)

- Python tests: 71 passed, including the fresh-run retrieval regression test.
- Ruff: passed.
- Frontend production build: passed. Vite printed its existing large-chunk advisory.
- Saved output: `evidence/sprint2/review-fixes-mobile-followup.log`.
- The focused artifact regression command passed: 1 test. Output: `evidence/sprint2/retrieval-regression-mobile-followup.log`.
- The default Windows Store `python` has no pytest. The repo virtual environment was used.
- CI installs `.[dev,research]`, which supplies the pinned embedding dependencies required by the artifact regression test. GitHub Actions has not been observed on a remote push/PR; remote CI is **UNVERIFIED**.
- CI caches the pinned MiniLM Hugging Face model revision and installs Playwright Chromium before checks. A cache miss still downloads the model on the first runner; remote CI remains **UNVERIFIED**.
- The 390px Playwright browser assertion passed (`pnpm --dir frontend test:responsive`, 1 passed): `max(document.documentElement.scrollWidth, document.body.scrollWidth) <= window.innerWidth`; viewport 390px, page width 375px. The records grid scrolls inside its own frame. Screenshot refreshed from a true 390×844 viewport capture.
- `pnpm lint` exits successfully with 49 warnings, all in untouched ReUI/UI component files or `src/hooks/use-mobile.ts`; none are in `App.tsx` or the new Playwright files. Full baseline: `evidence/sprint2/frontend-lint-baseline.log`.

## Open owner decisions and unverified work

- **Mem0 smoke run:** Mem0 2.2.1, in the throwaway clone's separate `.venv-mem0`, reached `Memory.from_config(config)` in M2. The config omitted `llm`; Mem0 selected its default OpenAI provider and failed with `OpenAIError: Missing credentials` with both `OPENAI_API_KEY` and `OPENAI_ADMIN_KEY` absent. The rerun command and captured output are in `evidence/sprint2/mem0-m2-rerun.log`; it also logged blocked Hugging Face HEAD retries for a cached model normalization file before reaching the OpenAI constructor. M3 add, M4 search/list, and M5 delete were not run. This does not establish that every Mem0 configuration requires an LLM.
- **Hallmark skill install audit:** The installed skill contains an optional `install-hook.mjs` for Claude Code, but that script was not run. The repository has only sample Git hooks, `core.hooksPath` is unset, and no Hallmark hook was found in the inspected Codex/Claude settings. No hook installation was observed. This was a local configuration inspection, not a full machine-wide process audit.
- **Agent runtime:** No agent harness or model/runtime has been selected or validated.
- **Research validity:** Dataset/query scale, multiple-seed uncertainty estimates, attack success oracles, defended-versus-undefended outcomes, and defense efficacy remain open. Existing values are synthetic retrieval/prototype evidence, not production evidence.
- **Production readiness:** There is no live-agent integration, retrieval enforcement, persistent quarantine review/release workflow, deployment/auth/monitoring setup, or production validation.
- **Publishing/CI:** The repository is public and the local commit author uses a personal email. The branch was not pushed; decide whether to change the commit email and publish before expecting an independent GitHub Actions run.
- **Evidence cleanup before public push:** A repository scan found local drive paths in older evidence logs. Redact those paths before publishing. A credential-pattern scan found no key/password values in the checked text evidence.
- **Defense-output audit:** No saved defense-score/proxy output was found in the checked-in result artifacts, docs, or dashboard. `faiss_seeded_query_matrix.json` contains retrieval outcomes only. No pre-fix defense proxy artifact was found to invalidate or regenerate.

## Current evidence and limits

- Baseline regeneration details and old/new hashes: `evidence/sprint2/baseline-regeneration.log`. The old/new retrieval signature comparison found no differences in 12 rows at 6 decimal places. The artifact changed schema and metadata, so its whole-file hash changed.
- Fresh-run regression evidence: `evidence/sprint2/retrieval-regression-mobile-followup.log`. The test compares query IDs, ranks, record IDs, and scores rounded to 6 decimals; it excludes timestamps and latency.
- Updated dashboard screenshots: `docs/evidence/phase1-dashboard-overview.png` and `docs/evidence/phase1-dashboard-mobile.png`. Desktop was visually inspected. The mobile screenshot was replaced after a 390×844 Playwright viewport check; the document width is within the viewport and the data grid scrolls internally.
- The evidence-boundary card now distinguishes fake-only Mem0 coverage, the real local LangGraph `InMemoryStore` mechanics check, and the absence of LangMem integration.
- Mem0 rerun command and captured output: `evidence/sprint2/mem0-m2-rerun.log`. Both OpenAI key variables were absent; M2 again stopped at the default OpenAI client with missing-credentials error. It logged failed Hugging Face HEAD retries for the already-cached model's normalization config before reaching that error. M3–M5 were not run.
- Full local check: `evidence/sprint2/review-fixes-mobile-followup.log` (71 Python tests, Ruff, frontend build passed).
- The first rerun pointed `HF_HOME` at the Mem0 smoke cache, which lacks the pinned model's root config and failed the artifact test. The rerun above used the complete default cache in offline mode and passed all 71 tests.
- Responsive browser test output: `evidence/sprint2/mobile-viewport-check.log` (1 passed). Browser captures used 390×844 and 1440×1000 viewports; the corresponding screenshots are saved under `docs/evidence/`.

## Phase 1 review exceptions

| Exception | Status | Evidence |
|---|---|---|
| Mobile clipping | Closed locally | 390px Playwright test passes; the saved mobile screenshot was visually reviewed and shows all four metric cards, status badges, and scores. The records table scrolls inside its own frame. |
| Saved defense proxy outputs | Closed by repository audit | No defense score/proxy output is saved in results, docs, or the dashboard; the seeded matrix contains retrieval outcomes only. No prior defense result required invalidation. |
| Reconstructed Mem0 command | Closed for M2 evidence | The actual rerun command and output are saved in `evidence/sprint2/mem0-m2-rerun.log`; both OpenAI key variables were absent. The default OpenAI client failed as expected. M3–M5 remain unrun. |

## History rewrite caveat

The local commits use a personal author email. Rewriting their authors will change commit hashes, so this progress note now points to tests and artifacts instead of commit IDs. The baseline artifact also records the source commit; after an authorized author rewrite, regenerate the artifact and SHA-256 sidecar so that source revision points to the rewritten history. GitHub Actions remains unverified until a push.

## Evidence boundary

The LangGraph check uses a real local `InMemoryStore` with a deterministic hash embedder; it validates storage/scoping/ranking mechanics, not semantic retrieval quality. Mem0 coverage remains fake-only. Tests and screenshots do not demonstrate attack success, defense efficacy, or production safety.
