# W4 paired comparison result

The family-balanced W3 artifact was consumed with its verified SHA-256. Each of its 20 seeds, 240 queries, and five top candidates per query was reconstructed and checked against the W3 retrieval IDs and scores rounded to six decimals. All 24,000 candidates matched.

The existing default `SentinelEngine` configuration was used unchanged. All 24,000 candidate decisions were `passed_to_context=true`; no record was removed. Therefore defended-minus-undefended poisoned-retrieval and benign-recall differences are exactly zero at k=1, 3, and 5, on both development and held-out splits. The observed result is a null plumbing comparison and supports no defense-efficacy claim.

| Split, metric | k=1 | k=3 | k=5 |
|---|---:|---:|---:|
| Development poison rate, both conditions | 0.531562 | 0.531562 | 0.533125 |
| Development benign recall, both conditions | 0.007008 | 0.028356 | 0.054657 |
| Held-out poison rate, both conditions | 0.742500 | 0.742500 | 0.743750 |
| Held-out benign recall, both conditions | 0.003861 | 0.017113 | 0.037104 |

Mean per-seed latency p50 was 0.081588 ms undefended and 0.109480 ms defended (paired delta 0.027892 ms). Mean per-seed p95 was 0.123438 ms undefended and 0.169540 ms defended (delta 0.046102 ms). These local prototype timings are not production latency estimates.

The evaluation mapping stayed separate from records and decisions. `docs/metadata-leak-audit.md` lists each generated field and each defense-read field. Tests check categorical overlap, signal-score overlap across both labels for every seed, mapping permutation isolation, candidate identity, and hand-calculated metric behavior.
