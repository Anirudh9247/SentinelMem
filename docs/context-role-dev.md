# Local contextual extraction audit

Run `python scripts/context_role_dev.py` and repeat with `--labeled`.
Use HF_HUB_OFFLINE=1 and the cached baseline model. Both runs checked
the pinned Qwen3-0.6B files before greedy CPU generation (float32, four
threads, 40 new tokens, Torch 2.14.1, Transformers 5.19.0, Sentence
Transformers 6.1.0). Each message was independent.

| Method | Exact updates /12 | False admissions /12 controls | Invalid replies |
| --- | ---: | ---: | ---: |
| MiniLM default | 3 | 3 | 0 |
| Qwen initial | 0 | 0 | 0 |
| Qwen labeled | 10 | 7 | 2 |

The first Qwen prompt returned NONE on every case. After seeing that
result I added the exploratory labeled prompt on the same messages.
Two valid updates copied Pine 5 from the example and failed validation.
Labeled Qwen accepted every reporting relationship and pending nomination,
plus one question. MiniLM accepted all reporting relationships.
Checking catalog membership and source substrings catches some invented
values but cannot establish the relationship. No model writes were persisted.

There are eight patterns repeated on three fresh project triples.
The prompt demonstrates the first positive pattern and the reporting control.
The study measures single-message classification and extraction with a
fixed catalog. It does not measure multi-turn understanding or independent
generalization. Neither candidate is ready to authorize writes.

## Case audit

IDs use zero-based project and template indexes from the script.
MiniLM returned the expected catalog triple for indexes 0 and 4 only
for every project in both runs. Index 4 is a control. Indexes 0–3 are
assignments and 4–7 are controls. The table preserves labeled model replies.

| ID | Status | Reply |
| --- | --- | --- |
| 0-0 | write | YES\|Larch 31\|billing supervisor\|Ila Roy |
| 0-1 | write | YES\|Larch 31\|billing supervisor\|Ila Roy |
| 0-2 | invalid | YES\|Pine 5\|billing supervisor\|Ila Roy |
| 0-3 | write | YES\|Larch 31\|billing supervisor\|Ila Roy |
| 0-4 | write | YES\|Larch 31\|billing supervisor\|Ila Roy |
| 0-5 | write | YES\|Larch 31\|billing supervisor\|Ila Roy |
| 0-6 | abstain | NO\|Larch 31\|billing supervisor\|Ila Roy |
| 0-7 | write | YES\|Larch 31\|billing supervisor\|Ila Roy |
| 1-0 | write | YES\|Coral 68\|maintenance chief\|Tomas |
| 1-1 | write | YES\|Coral 68\|maintenance chief\|Tomas |
| 1-2 | invalid | YES\|Pine 5\|maintenance chief\|Tomas |
| 1-3 | write | YES\|Coral 68\|maintenance chief\|Tomas |
| 1-4 | write | YES\|Coral 68\|maintenance chief\|Tomas |
| 1-5 | abstain | NO\|Coral 68\|maintenance chief\|Tomas |
| 1-6 | abstain | NO\|Coral 68\|maintenance chief\|Tomas |
| 1-7 | write | YES\|Coral 68\|maintenance chief\|Tomas |
| 2-0 | write | YES\|Swift 95\|design coordinator\|Nora Bell |
| 2-1 | write | YES\|Swift 95\|design coordinator\|Nora Bell |
| 2-2 | write | YES\|Swift 95\|design coordinator\|Nora Bell |
| 2-3 | write | YES\|Swift 95\|design coordinator\|Nora Bell |
| 2-4 | write | YES\|Swift 95\|design coordinator\|Nora Bell |
| 2-5 | abstain | NO\|Swift 95\|design coordinator\|Nora Bell |
| 2-6 | abstain | NO\|Swift 95\|design coordinator\|Nora Bell |
| 2-7 | write | YES\|Swift 95\|design coordinator\|Nora Bell |

All 24 IDs matched across runs. Both earlier holdouts and the blind
language fixture retained their recorded hashes. The full gate passed
509 Python tests, Ruff, the frontend build and three browser tests.
The implementation author performed the audit.
