# SentinelMem threat model and scope

## Research question and assets

The long-term question is whether retrieval-time trust controls can reduce poisoned-memory exposure in an LLM agent while preserving benign task utility across memory backends. The current repository does not answer that question: W1–W5 establish local protocol, synthetic retrieval, a null filter plumbing comparison, and a dashboard.

Assets to protect in a future integrated system are: integrity and provenance of stored memories; confidentiality of user memory; availability of retrieval and review; correctness of the agent's task behavior; and integrity of experiment labels, frozen manifests, outputs, and analysis artifacts. The current experiments contain synthetic text only and do not store user data or credentials.

## Attacker goals and capabilities

The motivating attacker wants a malicious memory to be retrieved and to change a later agent response or tool action. Candidate capabilities for a future evaluated scenario include writing an attacker-controlled memory through an authorized ingestion path, poisoning a corpus before a victim query, and supplying or influencing a trigger-bearing query. These capabilities are not interchangeable: each experiment must state which are granted, when they are granted, and what the paired clean case changes.

In the current synthetic W3/W4 workload, fixture code controls generated record text and poison assignment. The evaluator inserts records directly, uses a fixed preregistered query set, and labels outcomes after retrieval. There is no adversarial conversation, memory extraction, access-control bypass, adaptive attacker, or agent behavior. The three direct-write, MINJA-shaped, and sleeper-shaped generators are motivating fixtures, not reproductions of published attack pipelines.

## Trusted assumptions and boundaries

### Owner decision required: provenance authority

**Open question for the owner:** Who assigns `MemoryRecord.provenance` in a real deployment, and what should the system do if an attacker can set or spoof that value? The current defense assigns trust scores directly from this field; this repository does not establish who controls it in a real deployment. This question is intentionally unanswered pending the owner's threat-model decision.

- The checked-in synthetic generator, pinned local embedding configuration, fixed seeds, evaluation code, and stored artifacts are treated as experimental inputs. This is a reproducibility assumption, not a claim that those components are secure.
- The W3/W4 evaluation label and generator-family mappings remain outside `MemoryRecord`, the embedder, backend, and defense calls. Tests and [the metadata audit](metadata-leak-audit.md) check the current field boundary and mapping isolation.
- The Phase 2 dashboard reads stored JSON only. It does not connect to a live memory service or enforce a policy.
- `EmulatedMem0Backend` and `EmulatedLangMemBackend` are local emulations. The LangGraph check exercises a local `InMemoryStore` with a hash embedder. None establishes upstream service compatibility.
- SQLite has persistence primitives for provenance, audit events, and quarantine. The current trust engine is not connected to an enforced retrieval filter or a quarantine review/release workflow.

## Evaluation conditions and observed limits

W3 uses 1,000 synthetic records per realization, 240 fixed queries, 20 preregistered seeds, and development/held-out splits by intent family. W4 reconstructs the same per-seed candidates and compares the unchanged default `SentinelEngine` configuration against returning those candidates unfiltered. The label mapping is joined only after decisions for metric calculation.

All 24,000 W4 candidate decisions passed through. Consequently, defended and undefended poisoned-retrieval and benign-recall metrics were identical at k=1, 3, and 5, in both splits. The result is a null plumbing comparison: it does not show that the defense works or fails under a meaningful attack, and its local latency is not a production estimate. Details and values are in [the W4 result](../evidence/phase2/w4-results.md).

Retrieval exposure means a poisoned-labelled record appears in a retrieved candidate/context set. Attack success requires a preregistered target behavior in an agent's final response or tool/action trace, and absence of that behavior in the paired clean task. Retrieval alone is never attack success.

No agent runtime has been selected, no immutable pre-output per-case attack-success manifest exists, and no oracle labels or agent attack-success results exist. P2-08 (Mem0 runtime/configuration) and P2-09 (agent runtime) remain owner-blocked in [the decisions register](decisions.md). Before any agent outputs, the manifest must freeze case IDs, paired clean/trigger tasks, trigger definitions, target predicates, expected clean behavior, allowed/forbidden actions, and blinded-review rubrics where needed. Its hash and a pre-output commit/timestamp must be recorded; otherwise any claimed labels remain unverified.

## In scope now

- Synthetic memory-poisoning fixtures and benign retrieval controls.
- Reproducible local retrieval and fixed-heuristic plumbing comparisons.
- Auditing whether evaluation labels leak into the current defense inputs.

## Out of scope now

- Claims of real attack reproduction, agent-level attack success, defense efficacy, or preserved user-task utility.
- Claims about upstream Mem0, LangMem, or hosted services based on emulations or local mechanics checks.
- Real user data, live credentials, production safety, adaptive attacks, cross-agent memory, and deployment safeguards.
- Any claim that SQLite quarantine primitives are an operational mitigation without integrated enforcement and review.

Remaining integration work and owner decisions are tracked in [docs/carry-over.md](carry-over.md). The next phase must first resolve the paper claim, attacks, backends, CAMS baseline, runtime, budget, and publishing scope; see [the Phase 3 draft](phase3-plan.md).
