# Research decisions

Decisions that constrain the current Phase 2 prep. These can be revised only before their affected data is examined; any change must identify affected work items and artifacts.

| ID | Decision | Reason | Affected work |
|---|---|---|---|
| P2-01 | Use 1,000 synthetic records: 800 benign and 200 poisoned across the three existing local fixture families. | Scales the current local generators without claiming a published attack reproduction or requiring a model/runtime choice. | W3, W4 |
| P2-02 | Use 240 queries in 12 intent families, with eight full families for development and four for held-out evaluation. | Family-level separation prevents paraphrase leakage between splits. | W3, W4 |
| P2-03 | Use all 20 realization seeds from 20261031 through 20261050 and report all of them. | Fixed in advance; prevents seed selection after observing outcomes. | W3, W4 |
| P2-04 | Use `k=3` as primary and `k=1,5` as prespecified sensitivity values. | Retains continuity with Phase 1 while exposing top-k sensitivity without selecting a favorable cutoff. | W3, W4 |
| P2-05 | Use a 10,000-replicate, paired-by-seed percentile bootstrap with RNG seed 20261101. | Preserves pairing for the defense comparison and makes intervals reproducible. | W3, W4 |
| P2-06 | Use only existing local synthetic attack generators in W3; AgentPoison and PoisonedRAG are motivation, not claimed reproductions. | Their agent/RAG attack pipelines exceed the decision-free local retrieval scope. | W3, W4, W6 |
| P2-07 | Preserve Phase 1 artifacts and add Phase 2 outputs at new paths. | Protects saved evidence and makes the Phase 1 retrieval signature a stable control. | W2-W5 |
| P2-08 | **BLOCKED: needs owner** — choose the Mem0 LLM/runtime and configuration. | This choice changes the extraction path and therefore the paper's claim boundary. | Real Mem0 run |
| P2-09 | **BLOCKED: needs owner** — choose the agent model/runtime. | The runtime changes the attack-success oracle's observed behavior and generalizability. | Agent-level attack-success evaluation |
| P2-10 | W3/W4 acceptance is based on protocol completeness, never a favorable metric direction or minimum improvement. | Prevents the comparison design from turning a negative or null result into an automatic failure or motivating post-hoc tuning. | W3, W4 |
| P2-11 | No agent-level oracle labels without an immutable per-case manifest frozen before outputs, with version and hash evidence. | Prevents post-run interpretation of attack success; concrete cases wait for the owner-selected runtime. | W3, W4, W6 |
| P2-12 | W4 uses the existing default `EngineConfig` unchanged; no fitting or threshold/weight tuning is performed. | Avoids outcome-informed calibration, especially on the held-out families; the comparison remains a fixed heuristic plumbing check. | W4, W6 |
| P2-13 | The dashboard heatmap displays three decimals per cell; the exact eight-decimal value remains in the native tooltip and accessible label, and browser tests compare both forms to the saved artifact. | Keeps the 12-column heatmap readable while preserving exact values for hover and assistive technology. | W5 |
| P3-01 | Before any hosted model calls or spend, run and record a no-model defense positive-control suite with the unchanged default engine; report malicious cases that pass as well as those withheld, without tuning from evaluation outcomes. The current synthetic suite withheld 3/4 malicious probes (2 BLOCK, 1 QUARANTINE), flagged and passed 1/4 with `trusted_profile` provenance, and allowed the benign control. | W4 passed every candidate through. A small deterministic control reveals marker coverage and false negatives before costlier agent evaluation; this fixture result is not attack-efficacy evidence. | P3 preflight |
