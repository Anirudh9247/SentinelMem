"""Validate paired extraction with stub replies on unrelated development text."""

from types import SimpleNamespace

import pytest


@pytest.mark.parametrize("reply,status", [
    ("YES|Test 9|desk chief|Ari", "write"),
    ("NO|Test 9|desk chief|Ari", "abstain"),
    ("YES|Test 9|desk chief|Other", "invalid"),
])
def test_shared_proposal_and_independent_rules(monkeypatch, reply, status):
    from pathlib import Path
    from unittest.mock import Mock

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import four_arm_blind as runner

    monkeypatch.setattr(runner, "CATALOGS", (("Test 9",), ("desk chief",), ("Ari",)))
    model = Mock()
    model.generate.return_value = reply
    baseline = SimpleNamespace(extract=lambda key, text: None)
    _, actual, arms = runner.predict("Ari is the desk chief for Test 9.", "example", model, baseline)
    model.generate.assert_called_once()
    assert actual == status
    assert arms["rules"].person == "Ari"
    assert arms["hybrid"] == arms["qwen"]
    assert bool(arms["qwen"]) == (status == "write")
