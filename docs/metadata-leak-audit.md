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
