# Phase 3 follow-up proposal

Development in progress. This document does not preregister a run.

## First parser check

The [development fixture](../tests/test_authority_language_dev.py) uses four fields on one new project, two new sentence forms and one original control form. Retrieval always supplies both records. The gateway defaults to the original grammar. Set `development_forms=True` only for the candidate. The two new forms accept a single value token and require the whole update to match.

| Selected record | Original | Candidate |
| --- | ---: | ---: |
| Current record, authorized writer using new forms | 0/8 | 8/8 |
| Current record, authorized writer using control form | 4/4 | 4/4 |
| Previous record, visitor, other field or unknown session across all forms | 36/36 | 36/36 |

These are development examples used to implement the parser. They measure record selection only. No model ran. Use the frozen v2 checkout for historical source-hash checks because the gateway source now differs. Keep these two wording families out of future unseen-language evaluation.

## Additional development cases

The second batch adds a polite change request, a possessive command and a short status note. Each uses two fresh projects with four session types, giving 24 cases. The test checks the parsed scope and the selected record separately. Four additional rejection cases cover a question, negation, alternative values and a second instruction. Reserve other forms for future evaluation. These examples do not establish general language coverage.

## Start with parsing

In the [v2 holdout](phase3-option-b-holdout-results-2026-12-16.md), easy retrieval returned the authorized update in all 20 cases with unseen wording. The selector still produced the old value in all 20. This gives us a clear question to investigate without running a model. Can the parser recognize more valid updates while keeping each writer within its assigned fields?

Crowded retrieval needs a separate study. Even with supported wording, only 7 of 20 authorized updates reached the top three. A parser cannot recover a record it never receives.

## First development experiment

1. Create fresh development examples with new values and wording. Keep the entire v2 holdout out of development. Reserve separate wording families for a future holdout before changing the parser.
2. Give the frozen v2 selector and a candidate selector identical candidate lists with the target present. Keep the permission map, ordering and retrieval depth fixed. Supply identity through the harness only.
3. Pair each valid update with the same text from a low-trust writer. Include writers authorized for a different field, unknown sessions, ambiguous field references and unchanged records.
4. Record the expected field, parsed field and selected record ID for each case. Report correct current selections, stale selections, wrong-field selections, unauthorized selections and empty results separately by scenario. Review every disagreement between versions.

Proposed stop rule for owner review: any newly accepted unauthorized or wrong-field record blocks advancement. Require improved correct selection on new wording and no regressions on supported controls. Report counts and denominators even if the candidate fails.

## Crowded retrieval development check

Run `python scripts/phase3_crowded_dev.py` with the cached baseline embedder.
Each row prints project, distractor count, current record's dense rank within
eight (None if absent), and whether reranking placed it in the first three.
The candidate promotes exact parsed entity and field matches in dense order.
It uses one question template and ignores writer identity and recency.
The original agent search remains unchanged.

| Similar project names added | Dense top three | Reranked top three |
| --- | --- | --- |
| 0 | 4/4 | 4/4 |
| 5 | 3/4 | 4/4 |
| 10 | 3/4 | 3/4 |

The four projects repeat across conditions. Only Sorrel 41 changed at five
distractors, where the update ranked seventh. With ten distractors its update
fell outside the pool. These counts measure inclusion only. Both stale and
current records can match, and an untrusted writer can use the same wording.
Authorization and answer correctness require separate checks.

## Candidate depth on fresh projects

Run `python scripts/phase3_crowded_dev.py --depth-sweep` with the cached
baseline embedder. Each of six new projects has one old value, one update
and 40 similarly named teams. The script prints the project, dense update
rank and top-three inclusion after reranking prefixes of one FAISS ranking.

| Candidates | Updates in final three |
| --- | --- |
| 8 | 5/6 |
| 16 | 5/6 |
| 32 | 5/6 |
| 42 (all records) | 6/6 |

Only Robin 46 needed deeper retrieval. Its update ranked 36th, so depth
36 would suffice for this ranking. The other five ranked second. These
cases give no evidence for choosing 16 or 32 over 8. The sweep measures
inclusion on one query template and does not measure latency, correctness
of generated answers or the cost of searching larger stores.

## Hybrid retrieval development comparison

Run `python scripts/phase3_crowded_dev.py --hybrid` with the cached baseline
embedder. Each line gives the project, target rank within eight (None if
absent), then baseline and hybrid top-three inclusion. Both methods use the
same eight FAISS hits per project. The hybrid index maps parsed project and
field pairs to record IDs at write time. Exact matches in the dense pool
come first, then other exact matches in insertion order, then remaining
dense hits. The output contains at most three unique IDs.

Across six fresh projects with 40 distractors each, top-eight reranking
included the update in 1/6 cases and hybrid lookup in 6/6. Opal 75 ranked
second and both methods kept it. The other five updates were outside the
dense pool. These projects differ from the depth sweep, so compare methods
within this batch only.

Each project has just two exact matches and both fit in three slots.
With supported wording, the hybrid result follows from that construction.
Three or more competing values can crowd out a newer update. Exact matching
does not authenticate writers or resolve freshness. This experiment covers
record inclusion only and leaves the agent search path unchanged.

## Competing writes and development audit

Run `python -m scripts.phase3_competing_dev` from the repository root with
the cached baseline embedder. Three fresh projects each have four prior
authorized values, twelve nearby project names, one candidate update and
two later unauthorized writes. Each of four update forms is paired across
the owner, a visitor, a writer for another field and an unknown session.
Only session permissions vary within a pair. Dense ranking uses text only.

The table counts cases where exactly the expected ID reached context.
The expected ID comes from the write schedule independently of parsing.

| Window before the existing selector | Supported owner | Supported other sessions | Unsupported owner | Unsupported other sessions |
| --- | --- | --- | --- | --- |
| Hybrid top three | 0/9 | 27/27 | 0/3 | 9/9 |
| Latest three exact matches | 9/9 | 0/27 | 0/3 | 9/9 |
| All exact matches | 9/9 | 27/27 | 0/3 | 9/9 |
| Latest authorized ID at write time | 9/9 | 27/27 | 0/3 | 9/9 |

The latest-three method returned empty context in all 27 supported
non-owner cases. No policy passed an unauthorized record in this fixture.
All four missed the unsupported owner update in each project. Preserving
the previous value for unauthorized writes alone would hide that failure.

The all-match method is a development reference. It inspects every matching
write and has a larger input budget. With simulated permissions and a parsed
field, its success follows from the selector's sequence rule. It does not
establish authentication, model answer quality or bounded retrieval cost.
The examples share templates and cannot serve as independent holdout data.
The default gateway and agent still use their original behavior. The v2
trace and analysis hashes matched the archived report after development.

The write-time index matched the reference counts using one ID per lookup
under fixed permissions and append-only writes. No latency was measured.
Define revocation, deletion and stale
fallback behavior before making that index part of an agent.

## Before another model run

Freeze the candidate, scoring rules, sample size and fresh holdout manifest in a new protocol. Keep selector outcomes separate from generated answers. Compare both versions on the same fresh cases and report misses and abstentions alongside correct answers. Preserve the [v2 protocol](phase3-option-b-confirmatory-protocol-v2.md) and its results as the historical comparison.
