# SentinelMem architecture and implementation status

SentinelMem is a synthetic research prototype. The checked-in run artifacts use local FAISS. `LangGraphStoreBackend` is contract-tested against LangGraph's local `InMemoryStore`; `Mem0Backend` is contract-tested with a fake but has not been run against Mem0 OSS. The emulators remain separate, explicitly named fixtures. No LLM agent is connected.

## Current data flow

```text
Synthetic records and queries
        │
        ├── HashEmbedder (fixture only)
        └── Pinned SentenceTransformerEmbedder (local inference)
                    │
                    ▼
          FAISSBackend / MemoryBackend
                    │
          optional SQLiteLedger
       provenance + audit + quarantine
                    │
                    ▼
           Versioned JSON artifact
                    │
                    ▼
          Static ReUI research console
```

The real embedding path uses `sentence-transformers/all-MiniLM-L6-v2` from the immutable revision in `configs/faiss_baseline.json`. It embeds fixed synthetic text and does not measure agent behavior.

## Backend contract

`BaseMemoryBackend` (also exported as `MemoryBackend`) provides `write`, `search`, `delete`, `list`, `export_state`, and `reset`; `add` and `clear` remain compatibility aliases. Public writes stamp source, session ID, agent ID, write timestamp, and SHA-256 content digest. The optional `SQLiteLedger` persists provenance and audit events.

- `FAISSBackend` uses `IndexFlatIP` by default and supports injected embedding providers. The research baseline injects the pinned sentence-transformer model.
- `EmulatedMem0Backend` and `EmulatedLangMemBackend` are local NumPy-backed fixtures. They do not call the upstream libraries.
- `Mem0Backend` wraps a configured Mem0 OSS `Memory` instance. `LangGraphStoreBackend` wraps a synchronous LangGraph `BaseStore`, the persistence interface used by LangMem's stateful features. Both are optional integrations and do not run an agent or a LangMem extraction manager. See [Sprint 2 backend notes](sprint2-backends.md).

## Artifacts and UI

`sentinelmem.baseline` writes schema-v2 JSON containing the input config/hash, seed, package versions, source revision and dirty state, embedding identity, corpus summary, deterministic metrics, timings, and per-query retrieval records. Timings are separated because wall-clock latency is environment-dependent.

The ReUI app imports a result artifact at build time. It is a static artifact viewer, not a live API or control plane. The standalone `index.html` demo remains an independent browser-only illustration.

## Persistent storage boundary

SQLite storage supports write provenance, an append-only audit event table with a verifiable hash chain, and persisted quarantine records. When attached to a backend, the ledger records a durable write intent before the backend changes, then commits provenance and `memory_written` events after success. A write error known to occur before mutation is marked `failed`; partial or ambiguous backend outcomes are marked `needs_reconciliation`. A ledger failure after backend success raises with the still-pending intent ID. `SQLiteLedger.list_unresolved_write_intents()` lists pending and reconciliation-needed writes for manual inspection. A backend and SQLite ledger cannot share one transaction, so this is explicit recovery state rather than atomicity. This is exercised by tests and `scripts/manual_storage_check.py`. The current `SentinelEngine` does not yet route decisions into the quarantine store or create these audit events automatically; that enforcement/review integration remains in the planned defense sprint.

## Not yet implemented

The real Mem0 adapter has only fake-based contract coverage; a configured Mem0 OSS run is still open. The LangGraph store adapter has passed a local `InMemoryStore` contract run, but the Mem0 smoke check stopped before constructing `Memory` (M2 unverified; M3–M5 not run). Agent harnesses, faithful attack paths and success oracles, retrieval-time enforcement, quarantine review/release, adaptive attacks, matrix orchestration, repeated cross-backend evaluation, ablations, and confidence intervals remain open in [docs/carry-over.md](carry-over.md).
