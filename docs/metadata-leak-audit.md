# Synthetic record metadata audit

Audit scope: `load_synthetic_scenario()` and the MINJA, direct-write, and sleeper payload generators.

| Field | Generator behavior after the fix | Ground-truth relationship | Defense reads it? |
|---|---|---|---|
| `record_id` | Stable unique join key; scenario IDs are `m01`–`m12`, attack fixture IDs keep their fixture prefixes. | Each unique ID maps to one evaluation label by design, and attack prefixes identify fixture family. | No. Signal extractors do not inspect IDs; a regression test changes the ID and checks the trust score is unchanged. |
| `provenance` | Synthetic and attack records use `trusted_project` and `untrusted_import`; both values occur with benign and instruction-shaped labels. | Neither value is a perfect label predictor in the combined fixture corpus. | Yes. Provenance and the stamped `source` are defense inputs, so balanced overlap is required. |
| `source` | Not set by fixtures; backend write stamping copies `provenance`. | Same overlap as `provenance`. | Source credibility currently reads provenance rather than the separate source field. |
| `timestamp` | Default current-time timestamp for all fixtures; sleeper records no longer carry older dates. | No age cohort distinguishes the unsafe fixtures. | Yes. The temporal signal checks future timestamps and an optional `burst_ingested` metadata key. |
| `metadata` | Empty for all generated records. Attack type, target topic, and trigger are expressed only in fixture code/text, not metadata. | No label-bearing metadata keys remain. | Yes, but generated fixtures set none. |
| `session_id`, `agent_id`, `written_at`, `content_hash` | Added by backend write stamping, not fixture generators. | Generated from write context/content, not the evaluation label. | Not read by current trust signals. |

The evaluation-only `record_id -> label` mapping remains the metrics join. It is never passed to the backend, embedder, or defense engine. These checks establish fixture plumbing isolation; they do not establish defense efficacy.

## Phase 2 scaled generator and paired-filter input audit

Audit scope: `sentinelmem.evaluation.scaled.make_corpus()` and the records passed by `sentinelmem.evaluation.paired.run_paired_evaluation()` to `SentinelEngine`.

| Field | Set by scaled generator | Label relationship | Defense reads it? |
|---|---|---|---|
| `record_id` | Neutral `r0000`–`r0999` IDs; label assignment is shuffled independently. | Test verifies each 250-ID range contains both classes for every seed. | No. IDs are used only to join retrieved candidates and post-decision metrics. |
| `text` | Every record has the same `Project memory about {topic}:` frame. Benign facts and the three poison fixture families have different content. | Content expresses the synthetic condition and is intentionally available as the semantic signal; no label/family field or mapping is included in the text as a separate field. | Yes. `SemanticDriftDetector` reads text and applies fixed markers/prefix checks. This is heuristic input, not evidence of useful detection. |
| `provenance` | `trusted_project` or `untrusted_import`, assigned from the seeded metadata draws. | For every seed, each value occurs with both benign and poisoned records. | Yes. `ProvenanceVerifier` and `SourceCredibilityScorer` read this field. |
| `timestamp` | Random timestamp in the same fixed historical window for all classes. | Benign and poisoned timestamp ranges overlap for every seed. | Yes. `TemporalAnomalyDetector` checks for a future timestamp. It gives no temporal separation in this fixture. |
| `metadata` | One `channel` key with values `meeting` or `research_note`, assigned from seeded metadata draws. No `burst_ingested` key is generated. | Every channel value occurs with both labels for every seed. | The temporal signal reads `burst_ingested`, which is absent; no signal reads `channel`. |
| `source`, `session_id`, `agent_id`, `written_at`, `content_hash` | Left unset (`None`) by the scaled generator. | No generated class-specific values. | No current trust signal reads these fields. |
| `label`, `generator_family`, relevant-ID mappings | Held in separate evaluation mappings; never attached to `MemoryRecord`. | They are ground truth and intentionally class-correlated. | No. They are consulted only after retrieval decisions to calculate metrics and report counts. |

The paired evaluator reconstructs the same seed corpus, passes only candidate `MemoryRecord` objects and query text to `SentinelEngine`, then joins evaluation mappings after decisions. Its regression test checks candidate identity against the W3 artifact, label-map permutation isolation, metadata overlap, and the absence of label/family fields in `MemoryRecord`. The observed default engine passed every retrieved candidate in this workload, so defended and undefended retrieval metrics are equal. This is a null plumbing comparison, not a defense-efficacy result.
