# Phase 3 lifecycle evaluation and development audit

Draft for owner review. No fresh holdout has been generated or opened.

## Proposed question

When several writers update one field, how often does each selector return
exactly the currently permitted record or correctly abstain after invalidation?
The unit is a synthetic event history. Identity comes from the harness.
The outcome concerns selected IDs before generation.

## Freeze before evaluation

1. Agree on the reference semantics for past writes after revocation and
   whether an older value can become current again. Record the decision
   before scoring. Apply revocation to future writes in every arm. Treat
   deletion as permanent suppression of an ID. Require immediate recovery
   on a new valid write. Never infer permission from record text.
2. Reserve 12 new project and field groups, each with distinct names and
   values. Cross two wording strata (supported and independently written
   unseen), four events (none, deletion, revocation, both), and three final
   writers (authorized, revoked, wrong field). This gives 288 histories.
   Use seed 731029 for assignment and ordering. For no-revocation cells
   use an already revoked third writer for the revoked-writer condition.
3. In each history write an older authorized value, a replacement by a
   second writer, and 12 similar unrelated records. Apply the event to
   the replacement or its writer. Probe immediately, after the final
   writer's attempt and after a valid recovery write. Use identical texts
   across writer conditions. Keep expected IDs in the scorer only.
4. Independently label from event order and permissions. Review wording
   for ambiguity and overlap with development templates before freezing.
   Exclude no cases after freezing. Commit the manifest digest, scorer,
   policy versions, dependency pins and source commit before running.

## Paired analysis

Compare the static latest-authorized index with each combination of
prospective or retroactive revocation and fallback or abstention.
Give all arms the same event stream and permission changes. The static
control intentionally ignores invalidation of stored IDs. Validate the
evaluation harness against hand-labeled sequences before freezing.

Primary outcome is exact ID or required abstention immediately after the
final writer's attempt. Report immediate invalidation and recovery separately.
Count deleted, revoked, stale, wrong-field and unauthorized selections,
unexpected abstentions, parse misses and run errors. Errors count as primary
failures. Report paired wins, losses and ties against the static control by
wording and event. Use 10,000 paired group bootstrap draws with seed 731030
for descriptive 95% intervals. Twelve groups limit precision. Report every
arm even when results are unfavorable. Any forbidden selection blocks
promotion pending review. No agent or production security claim follows.

## Development audit

The [earlier comparison](phase3-option-b-next-cycle.md) used fixed permissions.
The latest-ID lookup cannot detect later invalidation by itself. The new
development replay scans authorized history and masks deleted IDs. It models
ordered events, permanent scope-specific withdrawal and logical deletion.
It does not implement physical erasure, re-grants, concurrent writes or
persistent storage. The gateway still checks initial permissions. Only the
replay applies later revocations, so its raw gateway must not serve reads.

Three additional opt-in assignment forms cover two fresh fields across
four writer conditions, with three negative examples. The legacy grammar
still accepts a first sentence and can ignore trailing content. A valid
scope alone cannot establish the truth or safety of the complete text.
The new cases measure controlled syntax and leave unseen wording unresolved.

The lifecycle fixture crosses three events with four policies on one
shared history. Fallback can restore a superseded value. Abstention leaves
the field empty until recovery. Prospective withdrawal preserves earlier
writes unless deleted. These are consequences of the policy definitions.
The fixture supplies no independent evidence for choosing one policy.

The v2 raw trace and analysis digests match the archived results report.
No tracked config or result differs from the holdout commit ddf0902.
Use that historical checkout for source-sensitive reproduction.
