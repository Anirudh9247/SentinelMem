# Role assignment development audit

The [paired cases](../tests/test_role_updates_dev.py) enable
`LifecycleStudy(permissions, role_updates=True)` only for the candidate.
The gateway tries the existing parser first, then matches a complete
role assignment. It preserves the original text and permission checks.
Both historical studies default to the original path. Reproduce frozen
source hashes from their original commits.

Three projects, five wording variants, four lifecycle conditions and
four writer types give 240 paired histories. Each pair checks the
selected ID after the update, with retroactive revocation and abstention.

| Expected selection | Original | Candidate |
| --- | --- | --- |
| Current authorized assignment | 0/60 | 60/60 |
| Prior ID or abstention for other writers | 180/180 | 180/180 |

Only 15 distinct positive texts underlie these counts. Development used
the same examples to design and check the grammar. No estimate of
independent unseen-language accuracy follows from this comparison.

An additional eight-phrase probe found three false accepts (No-one,
She, Vacant). They are now regression cases. Two valid phrases still
missed, a multiword name and a change expressed with “has become”.
The candidate expects a single alphabetic or hyphenated name. The
exclusion list cannot resolve arbitrary pronouns or verify identities.
A missed authorized update can leave an older value visible.

The original 100-case manifest, trace and analysis and the 288-case
trace retained their SHA-256 digests. Neither historical evaluation was
rerun or rescored. The audit was performed by the implementation author.
