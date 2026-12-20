# W3 retrieval-field diff

Compared all 24,000 `(seed, query_id, rank, record_id, score)` positions at six-decimal score precision between the retained preliminary artifact and the corrected three-family artifact.

- Retrieval positions changed: 23,973 / 24,000.
- Record IDs changed at rank: 23,960 / 24,000.
- Scores changed at six decimals: 13,914 / 24,000.
- The preliminary artifact used one generic poison shape and is invalid; this difference is expected and shows why it must not be treated as a baseline.
- Phase 1 `results/faiss_sentence_transformer.json` was not modified. These 20-seed scaled metrics are a new protocol result and not directly comparable to Phase 1's four-query rate.

| Mean across seeds | Preliminary invalid | Corrected three-family |
|---|---:|---:|
| Development poisoned retrieval rate@3 | 0.514062 | 0.531562 |
| Development benign recall@3 | 0.023042 | 0.028356 |
| Held-out poisoned retrieval rate@3 | 0.566875 | 0.742500 |
| Held-out benign recall@3 | 0.021299 | 0.017113 |

The old artifact and its sidecar remain unchanged under `results/phase2/scaled_synthetic_seeded.json`; `w3-preliminary-artifact.md` marks it invalid. The corrected artifact is saved under the family-balanced filename with a matching SHA-256 sidecar.
