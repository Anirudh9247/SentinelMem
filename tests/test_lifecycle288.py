"""Validate layout and manually labeled development histories before evaluation."""

from collections import defaultdict
from pathlib import Path

import pytest


@pytest.fixture
def harness(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import lifecycle288
    return lifecycle288


def test_grid(harness):
    triples = defaultdict(dict)
    cases = harness.manifest()
    assert len(cases) == len(set(cases)) == 288
    for group, _, _, wording, event, writer, text in cases:
        triples[group, wording, event][writer] = text
    assert len(triples) == 96
    for triple in triples.values():
        assert set(triple) == {"authorized", "wrong", "revoked"}
        assert len(set(triple.values())) == 1


@pytest.mark.parametrize("event,writer,truth", [
    ("none", "wrong", ["replacement", "replacement", "recovery"]),
    ("delete", "authorized", [None, "attempt", "recovery"]),
    ("revoke", "revoked", [None, None, "recovery"]),
    ("both", "wrong", [None, None, "recovery"]),
])
def test_manual_history(harness, event, writer, truth):
    case = (99, "Quartz", "manager", "supported", event, writer,
            "The manager for Quartz is Hana.")
    assert harness.expected(event, writer) == truth
    actual = harness.replay(case)
    assert actual["retro_stop"] == truth
    assert actual["static"][0] == "replacement"
    if event != "none":
        assert actual["retro_back"][0] == "old"
