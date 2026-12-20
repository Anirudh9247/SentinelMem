# W1 blind review — first pass

Reviewer: fresh sub-agent with no inherited implementation context. No implementation edits were made.

## Findings

- **MAJOR — W3/W4 success criterion could reward no improvement or worse results without making that explicit.** Fixed by stating that acceptance is protocol/evidence completeness only; there is no required metric direction or minimum improvement, and all outcomes must be reported.
- **MAJOR — family-level split isolation was not an executable acceptance test.** Fixed by requiring a test that proves dev/held-out family disjointness and no overlap in normalized query templates or target mappings.
- **MINOR — “metric failure case” was ambiguous.** Fixed by specifying hand-calculated fixtures that force each primary metric, latency percentile, and interval to produce known values and fail on a deliberately wrong value.
- **MINOR — latency interval aggregation was underspecified.** Fixed by bootstrapping seed-level p50 and p95, not individual timings.

## Independent gate run 2

- Command: `.\.venv\Scripts\python.exe scripts\check.py` with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and `HF_HOME` unset.
- Result: 63 passed, 8 setup errors. `pytest` hit `WinError 5` scanning the reviewer process's `%LOCALAPPDATA%\Temp\pytest-of-aniru` directory. This is an environment permission failure; the test suite did not complete.
- Command: `pnpm --dir frontend test:responsive`.
- Result: failed before running the test due `EPERM` accessing `frontend\test-results`.
- Command: `.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests\test_baseline_artifact_reproducibility.py`.
- Result: 1 passed.
- The reviewer could not write its original raw gate log because workspace writes were denied in its sandbox. This report preserves the findings and outcomes returned to the primary agent.
