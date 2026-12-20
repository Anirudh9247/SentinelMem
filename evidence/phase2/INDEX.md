# Phase 2 evidence index

This index maps W1–W6 work, saved results, and their verification records. A passing local gate demonstrates repository checks only; it does not turn synthetic retrieval measurements into a paper claim or imply that GitHub Actions has run.

Local drive roots in evidence text files have been replaced with `<LOCAL_PROJECTS>` or `<USER_PROFILES>` placeholders so the records remain readable without exposing machine-specific paths.

## Work-item summary

| Work | Result | Primary records |
|---|---|---|
| W1 — preregistered design | Fixed seeds, query splits, metrics, bootstrap, and claim limits before implementation. | [Design](../../docs/phase2-design.md), [decisions](../../docs/decisions.md), W1 logs below |
| W2 — full Phase 1 score matrix | Saved query-by-record scores and a SHA-256 sidecar; legacy retrieval rows retained. | [Matrix JSON](../../results/phase2/phase1_full_score_matrix.json), [hash](../../results/phase2/phase1_full_score_matrix.sha256), W2 logs below |
| W3 — repeated synthetic evaluation | 20 seeds, 1,000 records and 240 queries per seed, fixed family split and bootstrap intervals. | [Family-balanced JSON](../../results/phase2/scaled_synthetic_seeded_family_balanced.json), [hash](../../results/phase2/scaled_synthetic_seeded_family_balanced.sha256), [retrieval diff](w3-retrieval-diff.md), W3 logs below |
| W4 — paired filter comparison | 24,000 candidates; all passed by the unchanged default engine. Defended-minus-undefended retrieval deltas are zero. This is a null plumbing comparison, not evidence of efficacy. | [Result summary](w4-results.md), [comparison JSON](../../results/phase2/paired_defense_comparison.json), [hash](../../results/phase2/paired_defense_comparison.sha256), W4 logs below |
| W5 — dashboard | Saved matrix, evidence boundary, stepper, browser coverage, and 1440px/390px screenshots. | [Dashboard test](../../frontend/tests/phase2-dashboard.spec.ts), [ReUI self-check](w5-reui-self-check.md), W5 logs and screenshots below |
| W6 — threat model | Closed locally. Explicit assets, attacker capabilities, assumptions, feature boundary, blocked choices, and limits are in the threat model. | [Threat model](../../docs/threat-model.md) |

The final project and browser gates are pending the owner-run commands because this agent sandbox cannot create pytest temporary directories or install the Playwright browser.

## W1 records

- Gates: [w1-gate.log](w1-gate.log), [w1-gate-iter2.log](w1-gate-iter2.log), [w1-gate-iter3.log](w1-gate-iter3.log), [w1-gate-iter3b.log](w1-gate-iter3b.log).
- Reviews: [w1-review-initial.md](w1-review-initial.md), [w1-review-iter2.log](w1-review-iter2.log), [w1-review-iter3.log](w1-review-iter3.log).

## W2 records

- Gates: [w2-gate.log](w2-gate.log), [w2-gate-iter2.log](w2-gate-iter2.log), [w2-gate-iter3.log](w2-gate-iter3.log).
- Reviews and resolution: [w2-review.log](w2-review.log), [w2-review-iter2.log](w2-review-iter2.log), [w2-review-iter3.log](w2-review-iter3.log), [w2-review-resolution.md](w2-review-resolution.md).

## W3 records

- Gates: [w3-gate.log](w3-gate.log), [w3-gate-iter2.log](w3-gate-iter2.log), [w3-gate-iter2b.log](w3-gate-iter2b.log), [w3-gate-iter3.log](w3-gate-iter3.log).
- Reviews: [w3-review.log](w3-review.log), [w3-review-iter2.log](w3-review-iter2.log), [w3-review-iter3.log](w3-review-iter3.log).
- Supporting records: [preliminary artifact note](w3-preliminary-artifact.md), [retrieval field diff](w3-retrieval-diff.md).
- Historical unbalanced-seed artifact: [JSON](../../results/phase2/scaled_synthetic_seeded.json), [hash](../../results/phase2/scaled_synthetic_seeded.sha256). Use the family-balanced artifact above for the accepted W3 result.

## W4 records

- Gates: [w4-gate.log](w4-gate.log), [w4-gate-iter2.log](w4-gate-iter2.log).
- Reviews: [w4-review.log](w4-review.log), [w4-review-iter2.log](w4-review-iter2.log).

## W5 records

- Gates: [w5-gate.log](w5-gate.log), [w5-gate-review-fix.log](w5-gate-review-fix.log), [w5-gate-review-fix2.log](w5-gate-review-fix2.log), [w5-gate-review-fix3.log](w5-gate-review-fix3.log), [w5-gate-final.log](w5-gate-final.log).
- Browser runs: [w5-browser.log](w5-browser.log), [w5-browser-review-fix.log](w5-browser-review-fix.log), [w5-browser-review-fix2.log](w5-browser-review-fix2.log), [w5-browser-review-fix3.log](w5-browser-review-fix3.log), [w5-browser-review-fix4.log](w5-browser-review-fix4.log), [w5-browser-final.log](w5-browser-final.log).
- Lint: [initial](w5-frontend-lint.log), [final](w5-frontend-lint-final.log). Lint exits successfully with the recorded baseline warnings; `App.tsx` has no warnings.
- Screenshots: [1440px](../../docs/evidence/phase2-dashboard-1440.png), [390px](../../docs/evidence/phase2-dashboard-390.png). Earlier precision/layout captures are retained with `-initial`, `-six-decimal`, and `-three-decimal` suffixes in `docs/evidence/`.

## Commit sequence

- `3228547` — preregistered Phase 2 design.
- `5ca609b` — full Phase 1 score matrix.
- `3d68a23` — seeded synthetic evaluation.
- `024e3f5` — paired default-filter comparison.
- `da78f90` — W5 dashboard and evidence.

These commits are local on the working branch. Remote CI is unverified until the branch is pushed and the workflow result is inspected.
