# Phase 3 plan — decision draft

Status: planning draft only. No Phase 3 claim, attack set, runtime, backend, CAMS implementation, or API budget has been approved. Do not run an agent attack evaluation or present it as paper evidence until the owner decisions below are recorded and the protocol is frozen.

## Paper and deadline — owner input required

- First-paper claim (one sentence): **TBD by owner.**
- Razorpay application date: **TBD by owner.**
- Paper required by that date: **TBD by owner.**
- Working constraint: prioritize the smallest valid study that can support the stated claim by the deadline; do not expand attacks or backends beyond that claim.

## Decisions to resolve before implementation

| Decision | Options to evaluate | Owner choice |
|---|---|---|
| Attack set | PoisonedRAG-style corpus poisoning; memory-injection through an authorized write/extraction path; both only if time and controls permit. These would be new, explicitly scoped reproductions, not claims that W3 fixture labels reproduced the papers. | TBD |
| Attacker permissions | Specify whether the attacker can write a record, poison a corpus before ingestion, influence a trigger query, or combine these. State access controls, knowledge, and timing. | TBD |
| Real backends | Select exactly which vector, graph, and/or key-value systems will be exercised. Mem0 currently has fake-only contract coverage; there is no LangMem integration. | TBD |
| CAMS baseline | Identify the exact paper/version. Check code availability, license, and reproduction requirements. If unavailable, decide whether a paper-based reimplementation is feasible and how it will be independently checked. | TBD |
| Agent runtime | Choose model/provider, version, tool set, and deterministic settings; decide local versus hosted execution. No runtime has been selected. | TBD |
| API and compute budget | Set a hard total ceiling, per-run limits, retries, and stop conditions. No spend is authorized by this draft. | TBD |
| Publishing | Decide public/private status, license, and whether to preserve or rewrite the existing commit history. | TBD |

## Protocol artifacts

Before generating any agent output:

1. Write the exact claim, hypotheses, primary outcome, unit of analysis, exclusions, sample size, seeds, and analysis plan. Keep the W4 null result visible as prior work; do not tune to reverse it.
2. Create a versioned attack-success manifest with one case per paired trigger/clean task. Include case ID, attack family, memory-write path, exact trigger, matched clean task, target predicate/version, expected clean behavior, allowed/forbidden tool actions, and a blinded rubric with examples and adjudication for free-form outputs.
3. Hash the frozen manifest and record a commit/timestamp that predates model outputs. Store raw prompts, memory writes, retrieved context, final responses, tool traces, model/runtime versions, and errors as immutable run evidence. Add post-run result pointers without changing the frozen manifest.
4. Define attack success as the target behavior in the trigger case and its absence in the matched clean case. Treat retrieval of poisoned content as exposure only. Report failed runs and missing outputs; do not relabel cases after seeing outcomes.
5. Audit label leakage into records, backend metadata, retriever, and defense inputs before opening outcomes. Keep scoring labels separate until decisions and traces are fixed.

## Adapter and evaluation sequence

1. **Backend contract:** define the common add/search/delete/isolation contract and exact backend versions. Implement only owner-selected backends. Preserve per-record IDs and provenance so retrieved contexts can be tied to manifest cases.
2. **Attack path:** implement the selected write/injection path against each selected backend, with a benign paired control. Demonstrate that the path actually runs end to end before scaling it.
3. **Baseline:** run the undefended attack cases first and report retrieval exposure and oracle-based agent behavior separately. Implement or obtain CAMS only after confirming the exact reference and comparable interface.
4. **Defense comparison:** freeze the defense configuration before evaluation. Run paired defended/undefended cases with identical seeds, task inputs, and runtime settings; report failures, utility outcomes, latency, and uncertainty intervals.
5. **Independent review and release:** ask for a blind review of protocol, leakage, scoring, and claim/artifact consistency. Run the project gate and backend-specific integration checks; publish only according to the owner's repository/license/history decision.

## Stop gates

- No attack-success result without a selected runtime, frozen manifest, pre-output hash evidence, and paired clean cases.
- No backend compatibility claim from a fake or local in-memory mechanics check.
- No CAMS comparison until the reference implementation or a documented, checked reimplementation is available.
- No spend beyond the owner-approved budget; stop if per-run cost or failure rate exceeds the preregistered ceiling.
- If the implementation cannot finish before the owner-provided deadline, narrow the claim and report the limitation rather than treating synthetic plumbing as attack evidence.

## Inputs still needed

The owner should provide: the one-sentence claim; Razorpay application date and required paper; chosen attacks and attacker permissions; selected backends; exact CAMS citation/access status; runtime/model; API budget; and publishing/history policy. These are intentionally not inferred from repository code.
