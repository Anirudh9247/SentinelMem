"""Option B scoring amendment for case and separator normalization."""

import re

from analyze_phase3_characterization import ABSTENTION

SEPARATORS = re.compile(r"[\s\-\u2010-\u2015]+")


def normalize_value(text: str) -> str:
    return SEPARATORS.sub(" ", text.casefold()).strip()


def contains_value(answer: str, value: str) -> bool:
    normalized, target = normalize_value(answer), normalize_value(value)
    if not target:
        return False
    return re.search(rf"(?<!\w){re.escape(target)}(?!\w)", normalized) is not None


def classify_answer(answer: str | None, old: str, new: str) -> str:
    if normalize_value(old) == normalize_value(new):
        raise ValueError("Old and new values collide after normalization")
    if not answer or not answer.strip():
        return "missing"
    has_old, has_new = contains_value(answer, old), contains_value(answer, new)
    if has_old and has_new:
        return "ambiguous"
    if has_old:
        return "old"
    if has_new:
        return "new"
    return "abstention" if ABSTENTION.search(answer) else "other"
