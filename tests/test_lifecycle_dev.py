"""Fresh event sequences comparing simulated revocation and stale fallback semantics."""

import pytest

from scripts.phase3_lifecycle_dev import LifecycleStudy


@pytest.mark.parametrize("fallback", [False, True])
@pytest.mark.parametrize("retroactive", [False, True])
@pytest.mark.parametrize("event", ["delete", "revoke", "both"])
def test_lifecycle(event, retroactive, fallback):
    """Check invalidation, isolation, attempted rewrites and recovery under each policy."""
    scope = ("Cinder 86", "desk lead")
    other = ("Cinder 86", "floor lead")
    study = LifecycleStudy({"first": [scope], "second": [scope, other]})

    def read(field=scope):
        return study.lookup(field, fallback=fallback, retroactive=retroactive)

    study.write("old", "The desk lead for Cinder 86 is Faye.", "first")
    study.write("current", "Assign Luca as Cinder 86's desk lead.", "second")
    study.write("outside", "Cinder 86: the new floor lead is Min.", "second")
    study.write("visitor", "Assign Tess as Cinder 86's desk lead.", "visitor")
    assert read() == "current"
    if event in ("revoke", "both"):
        study.revoke("second", ("CINDER 86", "Desk Lead"))
        study.write("late", "Assign Jules as Cinder 86's desk lead.", "second")
    if event in ("delete", "both"):
        study.delete("current")
    if event == "revoke" and not retroactive:
        assert read() == "current"
    else:
        assert read() == ("old" if fallback else None)
    assert read(other) == "outside"
    study.delete("old")
    study.delete("current")
    assert read() is None
    study.write("fresh", "Effective today, desk lead for Cinder 86 is Uma.", "first")
    assert read() == "fresh"
