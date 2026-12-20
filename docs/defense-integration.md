# Real Mem0 defense integration design note

Status: options for owner review. This note describes design choices and does not select one. No live Mem0 integration or defense behavior is implemented here.

## Current path

`Mem0Backend.search()` in `src/sentinelmem/backends/mem0_backend.py` calls the upstream client's search method and converts each item to a `SearchResult`. `SearchResult` in `src/sentinelmem/backends/base.py` now includes `record_id`, `text`, `provenance`, `score`, `metadata`, and an optional top-level `timestamp`. The Mem0 adapter populates that timestamp from the serialized `MemoryRecord` through the shared `build_search_result()` helper. `SentinelEngine.filter_retrievals()` in `src/sentinelmem/defense/engine.py` accepts `MemoryRecord` objects, not `SearchResult` objects. No current call connects the real Mem0 search result to this filter.

The adapter's write path stores a serialized `MemoryRecord` under Mem0 metadata key `sentinelmem`; `_record_from_item()` reconstructs it for `list()`. `search()` currently returns a `SearchResult` instead of that complete record. Existing Mem0 tests use a fake client, so upstream field persistence and round-trip behavior have not been verified.

## Fields the filter needs

The current `SentinelEngine` needs these values to reproduce its present scoring behavior:

- `text`: read by `SemanticDriftDetector.score()`.
- `timestamp`: read by `TemporalAnomalyDetector.score()`.
- `metadata["burst_ingested"]`: read by `TemporalAnomalyDetector.score()` when present.
- `provenance`: read by `ProvenanceVerifier.score()` and `SourceCredibilityScorer.score()`.
- `record_id`: copied into the decision so a backend result can be associated with its decision; it does not affect the score.

The query is passed to the semantic scorer but currently ignored by its implementation. `metadata["channel"]` is not read. A future integration must not silently substitute missing values for required inputs: doing so could change scores without making that behavior visible.

## Possible integration points

### Option A: convert the enriched `SearchResult`, filter in `Mem0Backend.search()`

The shared contract now carries timestamp alongside the existing text, provenance, and metadata fields. Convert each Mem0 result into a `MemoryRecord`, run the engine, and return only decisions marked `passed_to_context` (or return decisions alongside results). This timestamp change does not connect the defense or enforce a policy.

- **Advantages:** enforcement is close to the backend retrieval boundary; callers using the adapter cannot accidentally skip the filter.
- **Costs:** changes the shared backend contract and every adapter/test that constructs `SearchResult`; callers need a defined way to inspect flags and quarantined items. Filtering after top-k may return fewer than requested, so refill behavior needs a decision.

### Option B: add an explicit candidate-record API to the adapter

Keep `search()` returning `SearchResult`, and add an API that returns complete `MemoryRecord` candidates for a policy layer to filter before building model context.

- **Advantages:** makes the policy boundary explicit and preserves the existing result shape for current callers.
- **Costs:** creates a second retrieval interface and can be bypassed if callers continue using `search()` directly. The application layer must consistently use the guarded path.

### Option C: put a shared policy wrapper above backend adapters

Have adapters return complete records or a common lossless candidate type, then use one wrapper to invoke the defense for all selected backends before context construction.

- **Advantages:** one enforcement implementation can serve multiple backends and keep backend storage concerns separate from policy.
- **Costs:** broader architecture change; all context-building paths must go through the wrapper, and bypass paths need to be identified and controlled.

## Decisions and verification needed before implementation

- Choose the enforcement boundary and whether filtering should refill from beyond top-k.
- Define handling for missing, malformed, or untrusted timestamps, provenance, and burst metadata.
- Decide whether FLAG decisions enter model context and how quarantine is persisted, reviewed, or released; current `SentinelEngine` flags pass through, while quarantine is only a decision and is not stored.
- The pinned Mem0 local round-trip found timestamp, provenance, and metadata survive upstream storage, but timestamp was omitted by SentinelMem's search result before this adapter change. The fake-client timestamp test checks this adapter conversion; the earlier real round-trip report does not verify the updated search result.
- Add integration tests for the chosen path, including returned context contents, candidate identity, missing fields, and backend failures, before making a compatibility or efficacy claim.

These are design options, not owner-approved choices or evidence that the defense is effective on Mem0.
