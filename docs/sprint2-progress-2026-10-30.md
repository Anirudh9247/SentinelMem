# Sprint 2 progress — 2026-10-30

## Completed in this review-fix sequence

| Work | Status | Commit/evidence |
|---|---|---|
| Top-k validation and audit-write recovery | Complete | `864556f`, `013db8c`, `708bcf3` |
| Cross-platform checks and CI workflow | Implemented locally | `d329b3b`; workflow has not run on GitHub because this branch was not pushed |
| FAISS normalization and label isolation | Complete for the checked-in synthetic fixtures | `9358f8d`, `dedc6c4`, `ec1a8ac`, `192e2b1`; details in `docs/metadata-leak-audit.md` |
| Artifact/UI consistency and dashboard update | Complete locally | `48d5282`, `2465ce2`; screenshots: `evidence/phase1-dashboard-overview.png`, `evidence/phase1-dashboard-mobile.png` |
| Strict attack names, explicit Mem0 scope, trust threshold validation | Complete | `7a47969`, `ad3dff4`, `1a63b37` |
| Remove unused temporal burst threshold | Complete | `54d8de6`; temporal signal still accepts an explicit `burst_ingested` metadata flag, but does not infer bursts from timing history |
| Fresh-clone setup and owner checks | Complete | `evidence/sprint1/clean-clone-check.txt`; that clean clone passed 35 tests at the time |

## Latest local validation

Command: `.venv\Scripts\python.exe scripts/check.py`

- Python tests: 70 passed.
- Ruff: passed.
- Frontend production build: passed. Vite printed its existing large-chunk advisory.
- Saved output: `evidence/sprint2/review-fixes-item10.log`.
- The default Windows Store `python` has no pytest. The repo virtual environment was used.
- GitHub Actions has not been observed on a remote push/PR. Its status is unverified.

## Open owner decisions and unverified work

- **Mem0 smoke run:** Mem0 2.2.1 was installed in a throwaway clone, but the reported run stopped before constructing `Memory`. M2 is unverified; M3–M5 were not run. This does not establish whether a model or key is required. Choose the local Mem0 embedder/vector store/runtime before resuming. Keep any credentials out of chat and source.
- **Agent runtime:** No agent harness or model/runtime has been selected or validated.
- **Research validity:** Dataset/query scale, multiple-seed uncertainty estimates, attack success oracles, defended-versus-undefended outcomes, and defense efficacy remain open. Existing values are synthetic retrieval/prototype evidence, not production evidence.
- **Production readiness:** There is no live-agent integration, retrieval enforcement, persistent quarantine review/release workflow, deployment/auth/monitoring setup, or production validation.
- **Publishing/CI:** The repository is public and the local commit author uses a personal email. The branch was not pushed; decide whether to change the commit email and publish before expecting an independent GitHub Actions run.

## Evidence boundary

The LangGraph check uses a real local `InMemoryStore` with a deterministic hash embedder; it validates storage/scoping/ranking mechanics, not semantic retrieval quality. Mem0 coverage remains fake-only. Tests and screenshots do not demonstrate attack success, defense efficacy, or production safety.
