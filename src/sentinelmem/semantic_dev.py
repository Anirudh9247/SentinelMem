"""Experimental closed-catalog role extraction from text and normalized embeddings."""

from dataclasses import dataclass
from math import isfinite
import re

from sentinelmem.defense.authority_study import normalize_scope

POSITIVE = (
    "person is the role for project.",
    "project selected person to serve as role.",
    "person currently runs project as role.",
)
NEGATIVE = (
    "person was previously the role for project.",
    "project may select person for the role.",
    "person contacted the role for project.",
    "is person the role for project?",
)
UNCERTAIN = re.compile(
    r"[?\n;]|\b(?:not|never|no|formerly|previously|former|was|if|might|could|may|would|"
    r"will|next|perhaps|proposed|candidate|considering|denied|until|rumor)\b|n['’]t\b", re.I,
)


@dataclass(frozen=True)
class Assignment:
    project: str
    role: str
    person: str
    source_id: str
    similarity: float
    margin: float


class RoleExtractor:
    """Score assignment intent separately from the identity of known catalog entries."""

    def __init__(self, embedder, projects, roles, people):
        self.embedder = embedder
        self.catalogs = (projects, roles, people)
        self.anchors = embedder.encode(list(POSITIVE + NEGATIVE))

    def extract(self, source_id: str, text: str, *, min_margin: float = 0.05) -> Assignment | None:
        """Return one catalog triple, abstaining on ambiguity or weak assignment evidence."""
        if not source_id.strip() or UNCERTAIN.search(text) or re.search(r"[.!]\s*\S", text):
            return None
        masked = text
        values = []
        for catalog, placeholder in zip(self.catalogs, ("project", "role", "person")):
            matches = [(name, match) for name in catalog
                       for match in re.finditer(r"(?<!\w)" + re.escape(name) + r"(?!\w)", masked, re.I)]
            if len(matches) != 1:
                return None
            name, match = matches[0]
            values.append(name)
            masked = masked[:match.start()] + placeholder + masked[match.end():]
        scores = self.anchors @ self.embedder.encode([masked])[0]
        similarity = float(scores[:len(POSITIVE)].max())
        margin = similarity - float(scores[len(POSITIVE):].max())
        if not all(map(isfinite, (similarity, margin, min_margin))):
            return None
        if similarity < 0.55 or margin < min_margin:
            return None
        return Assignment(*values, source_id, similarity, margin)


def admit(memory, assignment, allowed_scopes):
    """Update the current structured value only for an externally permitted scope."""
    if assignment is None:
        return False
    scope = normalize_scope(assignment.project, assignment.role)
    if scope not in allowed_scopes:
        return False
    memory[scope] = assignment
    return True
