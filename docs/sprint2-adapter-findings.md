# Sprint 2 adapter validation findings

## Scope and result

The common contract is implemented by `BaseMemoryBackend`: `write`, `search`, `delete`, `list`, `export_state`, `count`, and `clear`; `reset` delegates to `clear`, and `add` delegates to `write`. The pre-existing contract checks covered FAISS and the two NumPy emulators in `tests/test_backends.py`; they did not instantiate the new Mem0 or LangGraph adapters.

`tests/test_backend_contract.py` now runs shared behavior checks against FAISS, a clearly named `FakeMem0`, and a real LangGraph `InMemoryStore`. It checks write-time source/session/agent/timestamp/hash fields, exact-match retrieval order without comparing score scales, list/export, the `add` alias, existing and missing deletes, clear, reset, and clearing more records than the configured list limit.

The initial adapter run is recorded in [`evidence/sprint2/adapter-validation.log`](../evidence/sprint2/adapter-validation.log): 10 contract cases, 30 full-suite tests, and Ruff passed. After the namespace and registry regressions were added, [`evidence/sprint2/review-fixes-final.log`](../evidence/sprint2/review-fixes-final.log) records the final `scripts/check.ps1` run: 33 tests passed, Ruff passed, and the frontend production build completed. The LangGraph case used `langgraph` 1.2.18, Python 3.13.14, and pytest 8.4.2. Mem0 and LangMem packages were not installed; the Mem0 check is a fake-based adapter contract only.

## Findings and limits

- The real LangGraph store accepted the adapter's sync `put`, `search`, `get`, and `delete` calls with a deterministic 64-dimensional hash embedding. The test asserts the expected record ranks first for its identical text query; it makes no score comparison across backends.
- A regression case uses five records with `list_limit=2`. The first implementation of `clear()` deleted only one bounded list page; `clear()` now repeatedly drains the namespace until empty. See `test_langgraph_clear_removes_records_beyond_list_limit` in `tests/test_backend_contract.py`.
- `list()` and `count()` remain bounded by `list_limit`, as documented in `docs/sprint2-backends.md`. Evaluation datasets above that limit need a larger configured limit or pagination before those methods can represent the full dataset.
- `LangGraphStoreBackend` now requires an explicit namespace and filters prefix-search results to that exact namespace tuple. `clear()` deletes by each item's own namespace and key. Mem0 runs likewise need distinct entity scopes because `clear()` deletes the configured scope.
- Regression evidence for the registry hint, namespace isolation, and unbounded clear is in `review-fixes-baseline.log`, `review-fixes-namespace-list-red.log`, `review-fixes-namespace-clear-green.log`, and `review-fixes-clear-red.log` alongside the final green run.
- The fake Mem0 object covers the adapter call shapes used by SentinelMem. It does not establish that a particular Mem0 OSS version/configuration accepts those calls or can operate without a model configuration. A real Mem0 run remains pending the owner's Y4 choice.
- The adapter tests do not exercise an agent, an LLM, conversation extraction, attack success, or defense efficacy.

## Owner actions

- Y1 remains open: run the clean-clone install/check and save its evidence as described in `docs/manual-checks.md`.
- Y2 remains owner learning work; this validation does not require changing the plan's pytest or embedding exercises.
- Y4 remains open: select a Mem0 local embedder/vector store and an agent model/runtime. No Mem0 credentials or model/API keys were used here.
