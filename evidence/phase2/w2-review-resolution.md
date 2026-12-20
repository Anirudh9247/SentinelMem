W2 review resolution
===================
- Iteration 1 minor: test only required 12 unique IDs and artifact-derived query IDs. Resolved by asserting literal fixed query IDs q01-q04 and exact corpus IDs m01-m12.
- Iteration 2 major label said `.json.sha256` was missing. The repository convention is a sibling `<stem>.sha256`; `results/phase2/phase1_full_score_matrix.sha256` exists, its digest matches the artifact, and the focused test reads and verifies it. This was a naming misunderstanding, not a missing artifact. Iteration 2 minor exact IDs was resolved by the literal assertions.
- Iteration 3 minor: fresh/saved matrix scores are compared rounded to six decimals. Retained because six decimals is the declared retrieval signature precision; the saved artifact itself retains scores to eight decimals. No blocker or major finding remains.
- The blind reviewers' broader gate attempts encountered Windows pytest temp-folder permissions and Playwright EPERM. The root gate bundle passed with workspace permissions: 72 tests, Ruff, frontend build, responsive test (1), and matrix regression (1).
