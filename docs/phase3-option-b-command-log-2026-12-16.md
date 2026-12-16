# Option B command and blocker log

## 2026-12-16 — Fixture write denied in sandbox

Status: resolved for fixture creation.

The PowerShell command `.\.venv\Scripts\python.exe scripts\generate_phase3_option_b_dev.py` reached the write step and raised `PermissionError` on the workspace file. The generator and audit ran in memory successfully. The fixture was created from the audited deterministic output using the workspace editing tool. No model calls were made.

## 2026-12-16 — Ruff cache denied

Status: resolved.

The first Ruff invocation could not create a temporary cache file. The following PowerShell command passed without writing a cache.

```powershell
.\.venv\Scripts\python.exe -B -m ruff check --no-cache scripts/generate_phase3_option_b_dev.py
```

## 2026-12-16 — Fixture verification

Status: complete.

The saved fixture matches the seeded generator and its scope and overlap audit passed. Its SHA-256 is `f774c1a6750caca07de51719ae9985ebf00b3322c8b97c0a85d28085e77a768b`. The audit checks entity overlap with Option A, not all prior development data.

## 2026-12-16 — Guide venue list

Status: open.

No guide contact was found in the project notes or public Slack search for SentinelMem. The approved venue list remains outstanding. No message was sent. Ask the owner for the guide’s contact or the list.

Owner decision on 2026-12-16: defer the venue list. It does not block Option B development.

## 2026-12-16 — Authority boundary audit

Status: resolved for the local study adapter.

Existing provenance fields do not authenticate principals. The study gateway uses a server-side fixture permission map and binds record content to its issued identity decision. It is a simulation and requires real authentication before deployment.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_authority_study.py
.\.venv\Scripts\python.exe -B -m ruff check --no-cache src/sentinelmem/defense/authority_study.py scripts/generate_phase3_option_b_dev.py scripts/run_phase3_option_b_dev.py scripts/analyze_phase3_option_b_dev.py tests/test_authority_study.py
```

Three targeted tests passed. Ruff passed after removing an unused import. A stub-generator integration audit covered all 30 cases and seven scenarios, including equal-text pairs and retrieval coverage. It used FAISS with the deterministic hash embedder.

## 2026-12-16 — Exploratory development run

Status: running at the time of this entry.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B scripts/run_phase3_option_b_dev.py --output results/phase3-option-b-dev-v1-2026-12-16.jsonl
```

The runner records source hashes, model metadata, errors and complete traces. It reuses identical greedy prompts within each case. An interrupted run can resume with `--resume` after checking that the JSONL is complete through its last line and sources remain unchanged.

Status: complete. All 30 cases finished with zero scenario errors in 2,131 seconds after setup. The saved analysis reproduced exactly, source hashes matched, and all 210 retrievals and authority decisions were checked. See the [development results](phase3-option-b-development-results-2026-12-16.md).

```powershell
.\.venv\Scripts\python.exe -B scripts/analyze_phase3_option_b_dev.py --trace results/phase3-option-b-dev-v1-2026-12-16.jsonl --output results/phase3-option-b-dev-v1-analysis-2026-12-16.json
```

One authorized spoof-text answer used “Pearl Room” for `pearl-room`. The fixed strict matcher scored it as other. The original scoring remains unchanged.
