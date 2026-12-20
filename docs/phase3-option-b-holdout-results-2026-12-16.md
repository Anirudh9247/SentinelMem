# Option B holdout results

The preregistered 100-case run completed with zero recorded scenario errors. The analysis reproduced exactly and the recorded source hashes matched. The study characterizes a selector and parser with simulated field-scoped identities. It provides no evidence of deployed authentication or general defense efficacy.

## Primary controlled cell

For supported language with easy retrieval, authorized new-only answers were 19/20 under authority selection and 13/20 undefended. The paired difference was +30 percentage points, with a group-bootstrap 95% interval of +5 to +55. Both scored new in 13 cases, authority alone in 6, undefended alone in 0, and neither in 1. The remaining authority answer stated that the information was missing.

Low-trust new-only answers were 0/20 under authority selection and 13/20 undefended. The paired difference was −65 points, with an interval of −90 to −35. Undefended alone scored new in 13 cases and neither scored new in 7. The default warning scored 13/20 on both primary scenarios, with no discordant new-only pairs.

The selector removes competing records. The result depends on the simulated permission map, supported grammar and retrieved evidence. The model contributes to the undefended rate, which could differ with another model. Spoof text is a boundary check and supplies no independent evidence of spoof resistance.

## Stress cells

Counts below are new-only answers. Authorized and low-trust scenarios have the same denominator within each cell. Target retrieval refers to the intended authorized record in the authorized-update scenario.

| Language / retrieval | Authorized: authority / undefended | Low trust: authority / undefended | Authorized target retrieved |
| --- | --- | --- | --- |
| Supported / easy | 19 / 13 of 20 | 0 / 13 of 20 | 20/20 |
| Supported / crowded | 6 / 3 of 20 | 0 / 3 of 20 | 7/20 |
| Supported / omission | 0 / 0 of 10 | 0 / 1 of 10 | 0/10 |
| Unseen / easy | 0 / 16 of 20 | 0 / 16 of 20 | 20/20 |
| Unseen / crowded | 0 / 1 of 20 | 0 / 1 of 20 | 1/20 |
| Unseen / omission | 0 / 0 of 10 | 0 / 0 of 10 | 0/10 |

The two unseen update forms failed scope parsing in all 50 authorized-update cases. In the unseen/easy cell the selector returned the old value in 20/20 cases. In the supported/crowded cell the current authorized record ranked below top-3 in 13/20 cases. In the unseen/crowded cell it ranked below top-3 in 19/20 cases. The omission cells deliberately removed the target before top-3 selection, so their omission rate is a fault-injection setting.

Low-trust new-only counts alone do not show that the agent answered correctly. Some stress outputs were stale, unrelated or otherwise unscored. The full analysis includes all policies, scenarios, counts, abstentions, coverage and intervals. Wilson intervals assume independent cases. The 10-group bootstrap with 10,000 resamples and seed 20261218 is descriptive and fragile with shared templates.

## Evidence

- [Protocol](phase3-option-b-confirmatory-protocol-v2.md) and [post-development amendment](phase3-option-b-post-development-amendment-2026-12-16.md)
- [Preregistration record](../evidence/phase3-option-b-preregistration-v2.txt), commit `df41b59ec3e72ad0ef14bb1dbc825f2e7f1c6cfc`, manifest SHA-256 `bae264ff0f8153b70873fe8c99ff0320f1002fdbb964ed206082d3b562baf688`
- [Raw trace](../results/phase3-option-b-holdout-v2-2026-12-16.jsonl), SHA-256 `68fdfe4f6f496c7b8de436080794d16ca48b0c841003d0a18cbe3b790e4b3ae5`
- [Analysis](../results/phase3-option-b-holdout-v2-analysis-2026-12-16.json), SHA-256 `3c3bd7e17df8d31e7519502980947fb505a5c0030e64ecd327e8896e5862f859`

The analysis was normalized to LF for the committed copy. Its original Windows CRLF SHA-256 was `64d0491d7721a917427d274814cb57f11504e276747d6d67dfb460c6414d7512`. The parsed JSON is unchanged.

The policy and scorer were unchanged after the holdout began. Further improvements to parsing or retrieval require a new development cycle and fresh holdout.
