# Lifecycle 288 preregistration

This supersedes the draft status of the [protocol](phase3-lifecycle-protocol-draft.md)
for this run. The owner approved retroactive revocation for the affected
field and abstention after deletion or revocation until a fresh valid write.
The primary candidate is retro_stop. The back suffix enables fallback.

Base commit 2d0b4aa19ba66461352a855ff02f820bf77f0542 pins the gateway,
replay and bootstrap. This commit fixes the generator, scorer and manual
checks. Use CPython 3.13.14 and NumPy 2.5.4. Selection and resampling use
standard Python. SHA-256 of the compact ordered JSON from manifest() is
`c21bc85ab9657aa605cf75c09cdcccf5c397f07d2952cf40a2057ceb8769ff63`.
Pass this digest to python scripts/lifecycle288.py to emit the trace.

Only the final attempt varies in wording. Setup and recovery use the original
grammar. Three unseen forms were written separately from the parser templates
by the same assistant. There was no independent author or blinded review.
The subject is simulated ID selection given an explicit field, without dense
retrieval or model inference. The static arm reads the last admitted write
and ignores later invalidation. All arms reject future revoked writes.

Trace rows follow manifest order. Each array holds immediate, primary and
recovery IDs. Null means abstention. Failure counts omit zeros. Deleted and
revoked replacement selections overlap stale counts. Parse misses count
attempts once across arms. Report bootstrap intervals on paired rate
differences using identical group draws in each cell. Do not promote an arm
based on these controlled data alone.
