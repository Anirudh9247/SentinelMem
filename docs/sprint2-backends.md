# Sprint 2 backend integration notes

## Scope

The two adapters in this phase translate upstream memory storage APIs into `BaseMemoryBackend`. They do not add an agent loop or call a model themselves. Adapters accept already-configured upstream objects so the benchmark does not silently choose model, embedding, vector database, credentials, or namespace policy.

## Mem0 OSS

Install the optional package with `pip install -e ".[mem0]"`, configure a local Mem0 OSS `Memory`, then inject it:

```python
from mem0 import Memory
from sentinelmem.backends import Mem0Backend

memory = Memory()  # Supply the local Mem0 OSS configuration here.
backend = Mem0Backend(
    memory,
    user_id="sentinelmem-research",
    agent_id="sentinelmem-benchmark",
    run_id="baseline-01",
)
```

Writes call Mem0 `add` with `infer=False`, preserving the supplied synthetic text rather than asking an LLM to extract or rewrite facts. SentinelMem record fields are stored under a `sentinelmem` metadata key; the adapter uses the scoped `user_id`, `agent_id`, and `run_id` for reads and clear. Search scores and list pagination are supplied by the configured Mem0 store and can differ from FAISS.

## LangMem and LangGraph store

LangMem's stateful memory tools/managers use LangGraph's `BaseStore`. The adapter wraps that store; it does not invoke a LangMem manager. Install with `pip install -e ".[langmem]"` and provide a synchronous store configured with an index for semantic retrieval:

```python
from langgraph.store.memory import InMemoryStore
from sentinelmem.backends import LangGraphStoreBackend

store = InMemoryStore(index={"dims": 384, "embed": embedding_function})
backend = LangGraphStoreBackend(store, namespace=("sentinelmem", "baseline-01"))
```

The example's `embedding_function` must be a LangGraph-compatible embedding callable configured by the experiment owner. The store retains the complete record in its value and indexes the `text` field. Items without a configured vector index may not return meaningful semantic scores.

## Contract limits and follow-up

- The adapters normalize synchronous APIs. Async Mem0 or LangGraph stores are not accepted.
- Mem0 is scoped by entity identifiers. Do not share a scope between unrelated experiments if a call to `clear()` could remove data they own.
- `list()` and `count()` are bounded by `list_limit` (default 1000); increase this for larger evaluation sets or implement pagination before using large corpora.
- Backend-native rank scores are returned as-is; score scales are not calibrated across backends. Compare retrieval outcomes and record backend/model configuration before comparing scores.
- Contract behavior still needs to be exercised against injected fakes and configured upstream local stores. Live backend validation is separate from pure unit contract coverage.
- The next Sprint 2 work is an agent harness with explicit response/action success oracles, then repeated undefended attack-by-backend runs. These adapters do not complete those tasks.

## Upstream API references

- [Mem0 OSS memory operations](https://github.com/mem0ai/mem0/blob/main/docs/core-concepts/memory-operations/add.mdx)
- [LangMem memory tools and LangGraph store usage](https://langchain-ai.github.io/langmem/guides/memory_tools/)
