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
