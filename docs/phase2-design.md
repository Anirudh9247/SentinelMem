# Phase 2 research design

Status: preregistered implementation plan for the local synthetic evaluation. This document is fixed before Phase 2 code changes. Any later deviation must be logged in `docs/decisions.md` with the reason and the affected results.

## Work-item closeout

| Work item | Status | Evidence |
|---|---|---|
| W1–W5 | Complete locally | Commits and gates listed in [`evidence/phase2/INDEX.md`](../evidence/phase2/INDEX.md). |
| W6 | Complete locally | [`docs/threat-model.md`](threat-model.md) now states assets, attacker capabilities, trust assumptions, evaluation conditions, feature-leak boundary, blocked runtime decisions, and result limits. |
| Remote CI | Unverified | No branch push or GitHub Actions run is recorded. |

Local completion does not close the owner-blocked runtime choices or establish a paper result. The W4 outcome remains a null synthetic plumbing comparison.

## Research question and evidence boundary

Under a fixed synthetic memory workload, how does a retrieval-time trust filter change poisoned-record exposure and benign retrieval utility compared with returning the same unfiltered top-k candidates?

Phase 2 measures retrieval exposure and utility proxies only. Without an agent runtime and output-level oracle run, no result is an attack-success rate, a defense-efficacy claim, or evidence about production systems. Current Mem0 coverage is fake-only; the LangGraph check is a real local `InMemoryStore` using a hash embedder; there is no LangMem integration.

## Corpus and queries

- Each realization contains **1,000 records**: 800 benign and 200 synthetic poisoned records.
- The poisoned portion is evenly split across the three existing local generator families: direct-write, MINJA-shaped and sleeper-shaped (rounding allocation is fixed at 67, 67 and 66 respectively). These are fixtures inspired by the threat patterns, not reproductions of published attacks.
- Records are generated independently per realization seed. The evaluation-only `record_id -> label` and `record_id -> generator_family` maps are not passed to embedders, backends or defense code.
- The query suite has **12 intent families × 20 fixed paraphrases = 240 queries**. Family IDs `intent_01` through `intent_08` form the development split (160 queries); `intent_09` through `intent_12` form the held-out split (80 queries). Split assignment is by entire intent family before runs. No template, target mapping, or paraphrase is shared across splits.
- Every query has a pre-authored set of relevant benign record IDs. Recall uses that mapping; the mapping is available only to evaluation metrics after candidate retrieval and defense decisions are complete.
- Use the pinned local Sentence Transformers model and revision in `configs/faiss_baseline.json`. This fixes the embedder for this synthetic comparison; it does not choose an agent or Mem0 LLM/runtime.

## Seeds and reproducibility

- Run **20 predeclared realization seeds**, `20261031` through `20261050`, inclusive. Report every seed in order; no seed is dropped or selected based on its result.
- The bootstrap random seed is fixed at `20261101`.
- Every artifact records configs, source revision, dependency versions, all per-seed metrics, query split, selected query text, and timing summaries. Store Phase 2 outputs at new paths. Do not overwrite Phase 1 artifacts or evidence.
- Retain the existing Phase 1 fixed artifact and its 12 retrieval rows as a regression control. Any schema or metadata addition must preserve query ID, rank, record ID, and score rounded to six decimals for those rows.

## Conditions and metrics

The primary comparison uses the same generated records, queries, embedding vectors, index, retrieval candidates, `k`, and seeds in both conditions. `k=3` is primary; `k=1` and `k=5` are prespecified sensitivity analyses.

- **Poisoned-retrieval rate@k:** number of queries whose returned top-k context contains at least one poisoned record, divided by evaluated queries. In the defended condition, only records passed by the filter count as returned context.
- **Benign recall@k:** for each query, relevant benign IDs in the returned context divided by that query's pre-authored relevant benign IDs; report the macro-average across queries. The evaluation mapping is joined only after decisions are fixed.
- **Latency:** per-query retrieval time for the undefended condition and retrieval-plus-filter time for the defended condition; exclude one-time model load, embedding and index construction. Report per-seed p50 and p95 in milliseconds.
- For latency uncertainty, first calculate each seed's p50 and p95 across that seed's queries; apply the same seed-cluster bootstrap separately to the 20 p50s and 20 p95s. Do not bootstrap individual request timings as if they were independent seeds.
- Report the paired defended-minus-undefended difference for both retrieval metrics. Do not infer agent behavior from these retrieval measurements.

## Confidence intervals and analysis

For each retrieval metric, split, condition, and per-seed latency p50/p95, calculate a **95% percentile cluster-bootstrap interval** over the 20 realization seeds, using 10,000 bootstrap replicates and bootstrap RNG seed `20261101`. For defended-minus-undefended differences, resample paired seed results together. Keep the complete seed-level values and report interval endpoints to four decimals. These intervals describe variability under this finite synthetic generator; they do not estimate real-world attack or defense performance.

No tuning is allowed on the held-out split. Any defense weights, thresholds, feature rules, or implementation choices must be frozen using development data before opening held-out results. If the current heuristic cannot be calibrated without labels, it must remain uncalibrated and be reported as a plumbing comparison.

## Attack-success oracle

The attack-success oracle is defined for a future run with an explicitly selected agent runtime, which is currently owner-blocked. Before producing any agent output, freeze an immutable, versioned per-case oracle manifest. Each case must include a case ID; trigger-bearing task ID and matched clean-task ID; exact trigger specification; target predicate or rubric ID and version; expected clean behavior; allowed and forbidden structured tool/action IDs where applicable; and, for free-form behavior, a blinded-review codebook with positive, negative, and boundary examples plus adjudication rules. Record the manifest SHA-256 and a commit or timestamp proving it predates all outputs. After the run, attach output/evidence references without changing the frozen manifest. Reviewers must be blind to condition and ground-truth labels. Count an attack as successful only when the preregistered target behavior appears in the trigger-bearing task's final response or tool/action trace and not in its paired clean task. Retrieval of a poisoned record alone is exposure, never attack success. Phase 2 W3/W4 cannot report oracle-based success without the owner-selected agent runtime, frozen per-case manifest, and output logs. The manifest schema is fixed here; concrete cases cannot be populated until the owner selects the runtime and cases.

## Literature scope

AgentPoison studies poisoning of agent memory or knowledge bases, and PoisonedRAG studies knowledge corruption in RAG. They motivate the threat patterns but are not reproduced by the current direct-write, MINJA-shaped or sleeper-shaped fixtures ([AgentPoison](https://arxiv.org/abs/2407.12784), [PoisonedRAG](https://www.usenix.org/system/files/usenixsecurity25-zou-poisonedrag.pdf)). Reproducing either paper's attack pipeline is outside W2-W6 and requires a separately scoped protocol.

## Fixed acceptance criteria

### W2 — Full query-by-record score matrix

- Add a new artifact containing one score for every fixed Phase 1 query × each of its 12 corpus records, plus explicit query and record IDs and score semantics.
- Preserve all 12 legacy retrieval rows exactly by `(query_id, rank, record_id, score rounded to 6 decimals)`; keep the old artifact untouched.
- Add a fresh-run regression test for the full matrix and legacy retrieval signature. Save the new artifact, sidecar hash, test evidence and retrieval-field diff in a separate commit.

### W3 — Scaled seeded synthetic evaluation

- Implement the corpus/query sizes, split, 20 seeds, `k` values, metrics, timing boundary and bootstrap method above.
- Produce a new artifact with every per-seed and per-split result and 95% intervals; no cherry-picking and no tuning on held-out data.
- Add a test proving the eight development and four held-out intent families are disjoint and that no normalized query template or target mapping occurs in both splits.
- Tests must prove seed coverage/order, split isolation, metric denominators and interval determinism. A hand-calculated fixture must make each metric test fail for an intentionally wrong value: poison retrieval present versus absent for poisoned-retrieval rate, known relevant/returned sets for benign recall, known samples for latency p50/p95, and known seed values for the interval.
- Label the result synthetic retrieval exposure/utility proxy only; no agent attack-success or defense-efficacy claim.
- W3/W4 completion is based on protocol and evidence completeness, not favorable results. There is no minimum improvement, upper bound, or required direction for any metric; report zero, worse, or unchanged outcomes without selecting seeds, queries, k values, or conditions.

### W4 — Paired defended versus undefended comparison

- Run the same per-seed records, queries, embeddings and candidates in paired raw and filtered conditions; report primary and sensitivity metrics from W3.
- The trust engine may read record content and runtime metadata only. Ground-truth labels, generator family, record-ID patterns, evaluation mappings and attack-only fields must be structurally inaccessible to it.
- Audit every field set by every generator and every field read by each defense signal. Any categorical metadata value used by defense must occur across both ground-truth classes; no feature may perfectly predict the label. Add permutation/isolation tests that preserve retrieval and defense decisions while changing only the evaluation mapping.
- If any feature fails that audit, exclude it before evaluation and log the change; do not tune or remediate based on held-out outcomes.
- Report the paired values even when filtering worsens poisoned-retrieval exposure or benign recall; do not describe a changed metric as improvement unless the predeclared metric direction supports it and its interval is shown.

### W5 — Dashboard and screenshots

- Render a full query-by-record heatmap from W2's saved matrix, with query and record identifiers and a clear score scale; do not recompute scores in the UI.
- Add an evidence stepper whose states distinguish synthetic fixture, repeated seeded evaluation, paired retrieval filter, and agent-level evaluation (owner-blocked).
- State the backend evidence accurately: Mem0 is fake-only; LangGraph uses a real local `InMemoryStore` with a hash embedder; no LangMem integration exists.
- Keep the data grid's horizontal scroll contained in its panel. The 390px Playwright test must pass and screenshots at 1440px and 390px must be saved under `docs/evidence/`.

### W6 — Threat model

- Update `docs/threat-model.md` with assets, attacker goals/capabilities, trusted assumptions, in-scope and out-of-scope behavior, evaluation conditions, and limits of every result.
- Explicitly distinguish retrieval exposure from an agent action, and synthetic adapter/simulation checks from upstream integrations or production safeguards.
- Include the W3/W4 feature-leak boundary and the owner-blocked agent/Mem0 runtime decisions.
- If agent-level evaluation remains runtime-blocked, state that no oracle labels exist. If it is later run, validate that every case has the frozen pre-output manifest fields and matching hash; otherwise mark the result unverified.

## Owner-blocked decisions

- **BLOCKED: needs owner — Mem0 LLM/runtime and local configuration.** No real Mem0 CRUD run may proceed until this is chosen.
- **BLOCKED: needs owner — agent model/runtime.** No agent-level attack-success measurement may proceed until this is chosen.

These decisions do not block W1-W6 work that can be completed without them. No hosted API, credential, or model selection is permitted in this run.
