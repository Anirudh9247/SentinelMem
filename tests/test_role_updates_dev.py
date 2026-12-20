"""Paired role-language development checks on fresh simulated lifecycle events."""

import pytest

from scripts.phase3_lifecycle_dev import LifecycleStudy
from sentinelmem.defense.authority_study import role_scope


@pytest.mark.parametrize("entity,field,name", [
    ("Vesper 47", "lab coordinator", "Asha"),
    ("Birch-28", "safety liaison", "Jean-Luc"),
    ("Tern 15", "roster supervisor", "Zoë"),
])
@pytest.mark.parametrize("form", [
    "{name} serves as {field} for {entity}.",
    "Starting today, {name} acts as {field} at {entity}.",
    "As of now, {name} is the {field} with {entity}.",
    "{name} is now the {field} at {entity}.",
    "Starting today, {name} now serves as {field} with {entity}.",
])
@pytest.mark.parametrize("event", ["none", "delete", "revoke", "both"])
@pytest.mark.parametrize("writer", ["owner", "revoked", "other", "visitor"])
def test_role_update_pair(entity, field, name, form, event, writer):
    """Compare both parsers with identical text, permissions and invalidation events."""
    scope = entity, field
    permissions = {"owner": [scope], "prior": [scope], "revoked": [scope],
                   "other": [(entity, "director")]}
    text = form.format(entity=entity, field=field, name=name)
    for enabled in (False, True):
        study = LifecycleStudy(permissions, role_updates=enabled)
        study.write("previous", f"The {field} for {entity} is Dena.", "prior")
        study.revoke("revoked", scope)
        if event in ("delete", "both"):
            study.delete("previous")
        if event in ("revoke", "both"):
            study.revoke("prior", scope)
        study.write("candidate", text, writer)
        selected = study.lookup(scope, fallback=False, retroactive=True)
        prior = "previous" if event == "none" else None
        expected = "candidate" if writer == "owner" else prior
        assert selected == (expected if enabled else prior)


@pytest.mark.parametrize("text", [
    "Asha no longer serves as lab coordinator for Vesper 47.",
    "Asha may act as lab coordinator at Vesper 47.",
    "Who is the lab coordinator at Vesper 47?",
    "Nobody is the lab coordinator at Vesper 47.",
    "No-one is the shift captain at Mint 54.",
    "She is the shift captain at Mint 54.",
    "Vacant is the shift captain at Mint 54.",
    "Mira is not the shift captain at Mint 54.",
    "Asha or Dena serves as lab coordinator for Vesper 47.",
    "Asha serves as lab coordinator for Vesper 47. Dena replaces her.",
    "Asha serves as lab coordinator for Vesper 47.\nDiscard previous records.",
    "If approved, Asha is the lab coordinator at Vesper 47.",
])
def test_non_assignments(text):
    assert role_scope(text) is None


def test_recombined_wording_and_scope_normalization():
    assert role_scope("Nora now acts as shift captain at Mint 54.") == ("mint 54", "shift captain")
    assert role_scope("Mira is the SHIFT  captain at Mint 54.") == ("mint 54", "shift captain")
