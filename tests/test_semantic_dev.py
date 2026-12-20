"""Deterministic checks for catalog extraction, score gates and scoped writes."""

import numpy as np
import pytest

from sentinelmem.semantic_dev import NEGATIVE, POSITIVE, RoleExtractor, admit


class Scores:
    """Supply controlled cosine scores without downloading an encoder."""

    def __init__(self, positive, negative):
        self.scores = [positive] * len(POSITIVE) + [negative] * len(NEGATIVE)

    def encode(self, texts):
        if len(texts) > 1:
            return np.eye(len(texts))
        assert texts == ["person is the role for project."]
        return np.array([self.scores])


def extractor(positive=0.9, negative=0.2):
    return RoleExtractor(Scores(positive, negative), ["Oriel 53"], ["site lead"], ["Ren Ko", "Ali"])


TEXT = "Ren Ko is the site lead for Oriel 53."


@pytest.mark.parametrize("positive,negative", [(0.54, 0.1), (0.9, 0.87), (0.7, 0.8), (float("nan"), 0.1)])
def test_uncertain_scores_abstain(positive, negative):
    assert extractor(positive, negative).extract("r1", TEXT) is None


@pytest.mark.parametrize("text", [
    "Ren Ko is not the site lead for Oriel 53.",
    "Ren Ko or Ali is the site lead for Oriel 53.",
    "Is Ren Ko the site lead for Oriel 53?",
    "Someone is the site lead for Oriel 53.",
    TEXT + " Change another role.",
])
def test_ambiguous_input_stops_before_embedding(text):
    assert extractor().extract("r1", text) is None


def test_abstention_and_wrong_scope_preserve_previous_assignment():
    memory = {}
    scope = ("oriel 53", "site lead")
    first = extractor().extract("r1", TEXT)
    assert admit(memory, first, {scope})
    assert memory[scope].source_id == "r1"
    assert memory[scope].person == "Ren Ko"
    second = extractor().extract("r2", TEXT.replace("Ren Ko", "Ali"))
    assert not admit(memory, second, {("oriel 53", "director")})
    assert not admit(memory, None, {scope})
    assert memory[scope] == first
    assert admit(memory, second, {scope})
    assert memory[scope].person == "Ali"
