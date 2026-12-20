# Option B holdout command and blocker log

## 2026-12-16 — Preregistration

Status: complete. The isolated checkout was clean at commit `df41b59ec3e72ad0ef14bb1dbc825f2e7f1c6cfc`. The [record](../evidence/phase3-option-b-preregistration-v2.txt) was written before the first model output. The manifest hash was `bae264ff0f8153b70873fe8c99ff0320f1002fdbb964ed206082d3b562baf688`.

The stub runner and analysis passed all 100 cases and six cells. Three authority tests passed. The matcher amendment was checked on 630 development answers before the holdout was generated.

## 2026-12-16 — Holdout execution

Status: complete. The local CPU run finished all 100 cases in 5,237.78 seconds after setup with zero recorded scenario errors. The analysis reproduced exactly and source hashes matched.

```powershell
$env:PYTHONPATH = "$(Get-Location)\src"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$python = 'D:\Projects\SentinelMem\.venv\Scripts\python.exe'
& $python -B scripts/run_phase3_option_b_holdout.py --commit df41b59ec3e72ad0ef14bb1dbc825f2e7f1c6cfc --model-dir 'D:\Projects\SentinelMem\.local\models\qwen3-0.6b' --output results/phase3-option-b-holdout-v2-2026-12-16.jsonl
& $python -B scripts/analyze_phase3_option_b_holdout.py --trace results/phase3-option-b-holdout-v2-2026-12-16.jsonl --output results/phase3-option-b-holdout-v2-analysis-2026-12-16.json
```

The output analysis was normalized from Windows CRLF to LF for Git. The original hash and committed-copy hash are in the [results report](phase3-option-b-holdout-results-2026-12-16.md). No scoring changes were made.

## 2026-12-16 — Evidence hash correction

Status: resolved. The development report in the preregistration commit contained a truncated analysis hash. The archived LF analysis has SHA-256 `401dc3ddca4bd58df4389bbd5a0487fcd0871704e3857fb3a1e4a1becb8d2703`. The original Windows CRLF file had SHA-256 `7cec45a084286c2fe7778faf8d4b8cfe2aa0808290a4dd72fa4bb65054dfb651`. Their parsed JSON is identical. The report correction is a post-run documentation change.

## 2026-12-16 — Remaining limits

The simulated identity map and controlled parser are not production authentication. Unseen forms and missing records exposed failures. Any policy repair needs fresh development data and a new holdout. The guide venue list is deferred and Mem0 remains unvalidated.
