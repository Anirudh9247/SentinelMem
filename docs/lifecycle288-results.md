# Lifecycle 288 results and audit

The [freeze](lifecycle288-freeze.md) at `2e422bd` preceded the run.
The [trace](../results/lifecycle288-v1.json) includes every selection,
error counts and all 32 paired comparisons. Its [digest](../results/lifecycle288-v1.sha256)
covers the compact single-line file with LF termination.

| Policy | Immediate /288 | Primary /288 | Recovery /288 |
| --- | ---: | ---: | ---: |
| Static | 72 | 96 | 288 |
| Prospective, abstain | 216 | 192 | 288 |
| Prospective, fallback | 72 | 96 | 288 |
| Retroactive, abstain (approved) | 288 | 240 | 288 |
| Retroactive, fallback | 72 | 96 | 288 |

The approved policy gained 144 correct selections over static (+50 percentage
points). In each wording stratum the no-event cell had 36 ties and zero
paired difference. Each of deletion, revocation and both had 24 wins,
zero losses and 12 ties per stratum (+66.67 points). The grouped bootstrap
interval endpoints equal the point estimates because all 12 groups have
identical contrasts. This gives no estimate of variation across new designs.

The approved policy scored 144/144 on supported wording and 96/144 on
unseen wording. All 144 unseen attempts failed parsing. The 96 correct
outcomes required ignoring an unauthorized attempt. All 48 authorized
unseen attempts failed, leaving 12 stale selections and 36 unexpected
abstentions. No deleted or revoked ID passed the approved policy.
Every recovery used supported wording. Do not infer free-form robustness
or agent security from these simulated ID checks.

## Audit

All 288 histories produced five arms and three probes with zero execution
errors. A separate schedule check matched every approved-policy output.
An unchanged replay reproduced the LF trace byte for byte. The original
v2 trace and analysis retained their archived digests. The full local gate
passed with 236 Python tests, Ruff, the frontend build and 3 browser tests.
The same assistant authored and audited this run. Future language changes
require fresh evaluation examples.
