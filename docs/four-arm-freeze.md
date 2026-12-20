# Four-arm English extraction evaluation

Freeze all methods at 256aad4163a08f98ee2f8657f081ac5d4bc79d0e.
The runner pins the LF message digest. Three separate AI agents with no
prior chat, code or tools authored and labeled 16 messages each, eight
current assignments and eight controls. Each received one project, role
and name. They share a model family. The scorer author saw the examples
before inference. No filtering or prompt changes. Phrasing can overlap
development even though names and full messages are fresh.

Run python scripts/four_arm_blind.py offline. Use MiniLM's original
0.55 similarity and 0.05 margin, labeled Qwen3-0.6B greedy CPU float32,
the identical reply with the existing full-statement verifier, and
the verifier alone over all 27 catalog triples. Rules require a unique
hit. Keep labels, author grouping and expected tuples outside prediction.

Report exact triple recovery on 24 positives and false writes on 24
negatives. Count malformed replies as errors in both Qwen arms even on
controls. Retain every row and report correct rejections and results by
author. Compare paired outcomes. No tuning or promotion from this run.
Three clustered authors cannot establish population-level accuracy.
