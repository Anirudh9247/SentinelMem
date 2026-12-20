# English assignment generalization check

Parser commit 95a4288. Two separate AI agents without conversation history
or repository access authored and labeled the messages. Each received one
project, role and name plus the requested label counts. A supplied 20
assignments and 10 negatives. B supplied 12 and 8. Keep every line.

Compare the development gateway with role_updates off and on. Each line
gets a fresh gateway, first with a scoped owner and separately with a
visitor. Count owner acceptance on Y, owner false acceptance on N and
any visitor acceptance. The unit is a message. This measures write admission
for a known field, without verifying the value or generating an answer.
The prompts and names differ, so comparisons between sets cannot isolate
the effect of multiword names. Run python scripts/score_role_language.py.

## Results and audit

[Messages](../configs/role-language-blind.txt) and [scorer](../scripts/score_role_language.py)
were frozen in 0cccc81 before scoring. The 50 unique messages have SHA-256
`4845610d87729e36dc4cc8698338d0ada385aea22ec53c4ea92125fe19851524`.

| Accepted writes | Extension off | Extension on |
| --- | ---: | ---: |
| Owner assignments A | 0/20 | 1/20 |
| Owner assignments B | 1/12 | 1/12 |
| Owner negatives | 0/18 | 0/18 |
| Visitor, all messages | 0/50 | 0/50 |

Lifecycle lookup independently reproduced the scorer's accepted line numbers
using the same gateway. Both settings accepted line 39. Enabling the extension
also admitted line 1. The extension missed 30 of 32 valid assignments.
Two superficially similar statements on lines 1 and 31 differed in acceptance.
The latter begins with a two-word name outside the extension's grammar.
Neither parser was tuned on these results.

This small synthetic check exposes low coverage despite high rejection rates.
It cannot establish safety or general accuracy on human conversations. The
agents wrote independently but shared a model family. The implementation
assistant scored and audited the run. Neither prior holdout was rescored.
