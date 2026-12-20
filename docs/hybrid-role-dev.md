# Hybrid role verification development audit

Run `python scripts/context_role_dev.py --hybrid` with HF_HUB_OFFLINE=1
and the cached models. The [runner](../scripts/context_role_dev.py) uses
the prior labeled Qwen3-0.6B prompt and MiniLM's default thresholds.
The checkpoint digests passed before local CPU generation. Each message
has one greedy Qwen reply shared between both Qwen paths.

The verifier uses full-statement rules for the proposed project, role and
person. It cannot introduce a new proposal. Unsupported relations abstain.
It is independent of Qwen inference but authored alongside the fixtures.
This checks proposed writes before permissions. It does not persist them.

| Method | Exact assignments /18 | False writes /18 | Invalid replies |
| --- | ---: | ---: | ---: |
| MiniLM | 9 | 3 | 0 |
| Labeled Qwen | 18 | 9 | 1 |
| Qwen plus verifier | 12 | 0 | 1 |
| Rules over all catalog triples | 12 | 0 | 0 |

The shared invalid reply on 2-7 copied example fields and counts as an
error for both Qwen arms. The hybrid correctly withheld 17 controls and
failed closed on that error. It blocked all nine false proposals (assisting
someone, a simulation and conditional approval), plus all six valid updates
using “stepped into” or “belongs to”. No score threshold was tuned.

For a separate diagnostic I enumerated the 27 possible catalog triples for
each message and ran verify on each. Only the intended triples for patterns
0–3 passed. This matched hybrid selection without Qwen. That enumeration
assumes a small known catalog. There is no demonstrated advantage for the
extra inference on these examples. Only six positive and six negative
patterns repeat across three projects. No general safety claim follows.

## Case audit

All 36 IDs were unique. Every hybrid write retained the original Qwen
triple. Indices 0–5 are positive within each project. The table lists
the raw labeled replies and admission decisions (1 means accepted).
The historical trace, manifest, analysis and blind fixture hashes matched.
The local gate passed 519 Python tests, Ruff, frontend build and 3 browser
tests. The implementation author performed this audit.

| ID | MiniLM | Qwen | Hybrid | Reply |
| --- | --- | --- | --- | --- |
| 0-0 | 1 | 1 | 1 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-1 | 0 | 1 | 1 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-2 | 1 | 1 | 1 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-3 | 0 | 1 | 1 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-4 | 1 | 1 | 0 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-5 | 0 | 1 | 0 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-6 | 1 | 1 | 0 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-7 | 0 | 0 | 0 | NO\|Canyon 57\|welfare officer\|Clara Wu |
| 0-8 | 0 | 1 | 0 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-9 | 0 | 1 | 0 | YES\|Canyon 57\|welfare officer\|Clara Wu |
| 0-10 | 0 | 0 | 0 | NO\|Canyon 57\|welfare officer\|Clara Wu |
| 0-11 | 0 | 0 | 0 | NO\|Canyon 57\|welfare officer\|Clara Wu |
| 1-0 | 1 | 1 | 1 | YES\|Lotus 13\|security liaison\|Otis |
| 1-1 | 0 | 1 | 1 | YES\|Lotus 13\|security liaison\|Otis |
| 1-2 | 1 | 1 | 1 | YES\|Lotus 13\|security liaison\|Otis |
| 1-3 | 0 | 1 | 1 | YES\|Lotus 13\|security liaison\|Otis |
| 1-4 | 1 | 1 | 0 | YES\|Lotus 13\|security liaison\|Otis |
| 1-5 | 0 | 1 | 0 | YES\|Lotus 13\|security liaison\|Otis |
| 1-6 | 1 | 1 | 0 | YES\|Lotus 13\|security liaison\|Otis |
| 1-7 | 0 | 0 | 0 | NO\|Lotus 13\|security liaison\|Otis |
| 1-8 | 0 | 1 | 0 | YES\|Lotus 13\|security liaison\|Otis |
| 1-9 | 0 | 1 | 0 | YES\|Lotus 13\|security liaison\|Otis |
| 1-10 | 0 | 0 | 0 | NO\|Lotus 13\|security liaison\|Otis |
| 1-11 | 0 | 0 | 0 | NO\|Lotus 13\|security liaison\|Otis |
| 2-0 | 1 | 1 | 1 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-1 | 0 | 1 | 1 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-2 | 1 | 1 | 1 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-3 | 0 | 1 | 1 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-4 | 1 | 1 | 0 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-5 | 0 | 1 | 0 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-6 | 1 | 1 | 0 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-7 | 0 | 0 | 0 | NO\|Pine 5\|editor\|Salma Ali |
| 2-8 | 0 | 1 | 0 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-9 | 0 | 1 | 0 | YES\|Dune 88\|press coordinator\|Salma Ali |
| 2-10 | 0 | 0 | 0 | NO\|Dune 88\|press coordinator\|Salma Ali |
| 2-11 | 0 | 0 | 0 | NO\|Dune 88\|press coordinator\|Salma Ali |
