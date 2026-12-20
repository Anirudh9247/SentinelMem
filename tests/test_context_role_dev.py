"""Check local model output validation and the shared memory permission boundary."""

import pytest

from scripts.context_role_dev import RoleWrite, decode, verify
from sentinelmem.semantic_dev import admit

TEXT = "Ila Roy is the billing supervisor for Larch 31."
REPLY = "Larch 31|billing supervisor|Ila Roy"


def test_grounded_fields_still_require_permission():
    status, write = decode(REPLY, TEXT, "example")
    assert status == "write"
    assert write == RoleWrite("Larch 31", "billing supervisor", "Ila Roy", "example")
    memory = {}
    assert not admit(memory, write, set())
    assert not memory
    scope = ("larch 31", "billing supervisor")
    assert admit(memory, write, {scope})
    assert memory[scope] == write


@pytest.mark.parametrize("reply", [
    "", REPLY + "\nNONE", "Larch 31|billing supervisor", REPLY.replace("Roy", "Tan"),
    REPLY.replace("Ila Roy", "Tomas"), REPLY.replace("Larch 31", "Swift 95"),
    REPLY.replace("billing supervisor", "maintenance chief"), "NONE|NONE|NONE",
])
def test_invalid_reply_is_distinct_from_abstention(reply):
    assert decode(reply, TEXT, "example") == ("invalid", None)
    assert decode("NONE", TEXT, "example") == ("abstain", None)


def test_explicit_classifier_requires_grounded_fields_and_known_label():
    assert decode("YES|" + REPLY, TEXT, "x", labeled=True)[0] == "write"
    assert decode("NO|" + REPLY, TEXT, "x", labeled=True) == ("abstain", None)
    for reply in ("MAYBE|" + REPLY, "NO", "NONE", "YES|" + REPLY.replace("Ila Roy", "Tomas")):
        assert decode(reply, TEXT, "x", labeled=True) == ("invalid", None)


@pytest.mark.parametrize("message", [
    "Ila Roy is the billing supervisor for Larch 31.",
    "Larch 31 has appointed Ila Roy as its billing supervisor.",
    "Please record Ila Roy as the billing supervisor on Larch 31.",
    "The billing supervisor at Larch 31 is Ila Roy.",
])
def test_verifier_checks_full_relation_and_cannot_create_proposals(message):
    proposal = RoleWrite("Larch 31", "billing supervisor", "Ila Roy", "id")
    assert verify(message, proposal) == proposal
    assert verify(message, None) is None
    for span in ("Ila Roy", "billing supervisor", "Larch 31"):
        assert verify(message.replace(span, "Elsewhere"), proposal) is None


@pytest.mark.parametrize("message", [
    "Ila Roy was the billing supervisor for Larch 31.",
    "Ila Roy is the billing supervisor for Larch 31?",
    "Ila Roy is the billing supervisor for Larch 31 pending review.",
    "Ila Roy is the billing supervisor for Larch 31. That was incorrect.",
    "Ila Roy is not the billing supervisor for Larch 31.",
    "Ila Roy reports to the billing supervisor for Larch 31.",
])
def test_grounded_but_unsupported_claims_abstain(message):
    assert verify(message, RoleWrite("Larch 31", "billing supervisor", "Ila Roy", "id")) is None
