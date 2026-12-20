# Four-arm English assignment audit

[Freeze](four-arm-freeze.md) 92fd1ea preceded inference. The [fixture](../configs/four-arm-blind.txt)
contains 48 unique messages. No line duplicated the earlier blind set.
The [trace](../results/four-arm-blind.jsonl) and [SHA-256](../results/four-arm-blind.sha256)
preserve all decisions and raw model replies. No tuning or exclusions.

| Method | Exact /24 | Missed | Invalid positive | False write /24 | Correct rejection | Invalid control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MiniLM | 3 | 21 | 0 | 1 | 23 | 0 |
| Qwen | 16 | 0 | 8 | 14 | 6 | 4 |
| Hybrid | 3 | 13 | 8 | 0 | 20 | 4 |
| Rules | 4 | 20 | 0 | 0 | 24 | 0 |

Each cell below gives exact assignments / false writes / invalid replies.
Each author contributed eight positives and eight controls.

| Author and lines | MiniLM | Qwen | Hybrid | Rules |
| --- | --- | --- | --- | --- |
| Fern 1–16 | 2/1/0 | 5/6/3 | 1/0/3 | 2/0/0 |
| Beacon 17–32 | 1/0/0 | 8/6/0 | 2/0/0 | 2/0/0 |
| Falcon 33–48 | 0/0/0 | 3/2/9 | 0/0/9 | 0/0/0 |

The verifier blocked 14 incorrect Qwen proposals and 13 correct ones.
Hybrid retained lines 1, 17 and 21. Rules also recovered line 9, where
Qwen copied Pine 5 from the prompt. Ten of twelve invalid replies included
that example project. Invalid replies failed closed but received no credit.
MiniLM accepted line 8 about meeting the officer. No method demonstrated
both broad recovery and low false acceptance.

## Checks and limits

All 48 sequential IDs were present. A separate check reconstructed Qwen
outcomes from raw replies and the expected triples. All hybrid outcomes
agreed with the paired Qwen and rule decisions. Five prior evidence hashes
matched. The local gate passed 522 Python tests, Ruff, frontend build and
three browser tests. The build retained its chunk-size warning.

These are three AI authors from one model family. Project, person and
author vary together. The scorer author performed the audit. The rules
enumerate a small known catalog. Results characterize these messages only.
Keep the existing write path unchanged. Future changes need fresh examples.
