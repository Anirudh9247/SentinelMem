# Semantic role extraction development audit

Run `python scripts/semantic_role_dev.py` with the cached MiniLM revision
from configs/faiss_baseline.json. The [development script](../scripts/semantic_role_dev.py)
uses three projects, six positive templates and eight control templates.
The same author designed the fixtures and candidate. All numbers below
describe those development messages only.

## What gets stored

The [extractor](../src/sentinelmem/semantic_dev.py) requires one literal
catalog match each for person, role and project. It masks these names,
embeds the wording and compares the closest affirmative and negative
examples by cosine similarity. A weak affirmative match (below 0.55) or
small difference (below 0.05) produces no write. These developer-selected
cutoffs are exploratory. Neither score estimates a probability.

The caller provides allowed scopes independently. The in-memory mapping
keeps a person, project, role, source ID and both scores for the latest
accepted assignment. A rejected write leaves any previous value in place,
which can leave stale information visible. This isolated experiment does
not implement persistence, authentication, revocation or deletion.

## Observations

| Method | Valid updates admitted /18 | Controls admitted /24 |
| --- | ---: | ---: |
| Existing development gateway with role updates | 1 | 0 |
| Semantic candidate, margin 0.05 | 6 | 0 |
| Exploratory margin 0, same similarity floor | 12 | 3 |

All six default admissions had the correct person and scope. No visitor
write succeeded in 42 attempts. The baseline measures scope admission only.
The zero-margin check was added after the first run. It mistook reporting
to a role holder for holding that role on all three projects. Its margin
of 0.0387 exceeded the margins of both additional valid patterns (0.0016
and 0.0086). Lowering the threshold cannot separate those examples.

Masking collapses repeated examples to the same wording. One positive
template exactly matches an anchor after masking and accounts for three
of the six successes. Only one of the other five positive patterns passed.
Fixed catalog membership also limits coverage. Keep the candidate opt-in
until evaluated on independent wording with previously unseen combinations.

## Evidence boundary

The 100-case manifest, trace and analysis, 288-case trace, and 50-message
blind fixture retained their recorded SHA-256 values. No historical
evaluation was rerun. The [tests](../tests/test_semantic_dev.py) use
controlled scores to isolate abstention, permission checks and replacement.
