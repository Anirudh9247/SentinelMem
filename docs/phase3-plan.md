# Phase 3 plan — decision draft

Status: planning draft with proposed defaults for owner review. These proposals are not approved design decisions. Do not run an agent attack evaluation or present it as paper evidence until the owner decisions below are recorded and the protocol is frozen.

## Paper and deadline — owner input required

- Proposed first-paper claim (one sentence; owner approval required): **We evaluate memory-poisoning attacks and a defense on real memory backends, with a clearly scoped comparison against CAMS.**
- Razorpay application date: **TBD by owner.**
- Paper required by that date: **TBD by owner.**
- Working constraint: prioritize the smallest valid study that can support the stated claim by the deadline; do not expand attacks or backends beyond that claim.
- Schedule: **TBD after the application date and paper requirement are supplied.** Work backwards from the date, including time for implementation, independent review, and writing.

## Decisions to resolve before implementation

| Decision | Proposed default for review | Owner choice |
|---|---|---|
| Attack set | Evaluate two separately defined cases: corpus poisoning (PoisonedRAG-style) and injection through normal agent interaction. Treat both as new reproductions with explicit deviations; W3 fixture names do not count as reproductions. | Pending review of the exact papers/settings in the literature notes. |
| Attacker permissions | Define the permitted write path, corpus access, trigger-query influence, knowledge, and timing separately for each attack. | TBD |
| Real backends | Start with Mem0 OSS and one separately named vector store. Keep graph and key-value stores out of scope. Mem0 is currently fake-only in this repository, so validate a real Mem0 configuration before claiming it. | Select the vector store and confirm Mem0 scope. |
| CAMS baseline | Search for the exact cited paper's released code and license first. If no usable code is available, reimplement only the core mechanism and label it as a reimplementation, with an independent check. | Exact CAMS citation and code/license check pending; no CAMS reference is currently recorded in the repo docs. |
| Agent runtime | Use one low-cost model/runtime with fixed settings and cached raw outputs. | Exact provider, model/version, tool set, and execution location TBD. |
| API and compute budget | Set a hard total spend cap and per-run/retry ceiling before any hosted calls; cache outputs so completed cases do not incur rerun costs. | Exact cap and retry limits TBD. No spend is authorized yet. |
| Publishing | Preserve the existing history; do not rewrite commits. | Public/private status and license TBD. |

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

The owner should confirm or change the proposed claim, attacks, backends, and CAMS approach; provide the Razorpay application date and required paper; specify attacker permissions; select the exact vector store, runtime/model, and API budget; and decide repository visibility and license. The history decision is to keep existing commits unchanged. These inputs are intentionally not inferred from repository code.
