"""Fresh development examples for scope parsing with fixed retrieval."""

import pytest

from sentinelmem.defense.authority_study import AuthorityStudyEngine, StudyAuthorityGateway, fact_scope


@pytest.mark.parametrize("field,old,new", [
    ("release lead", "Suki", "Noemi"),
    ("alert channel", "harbor-desk", "quartz-desk"),
    ("cache lifetime", "317", "419"),
    ("cutover date", "2037-03-18", "2037-05-22"),
])
@pytest.mark.parametrize("form", [
    "For Kestrel 72, set the {field} to {new}.",
    "Kestrel 72's {field} is now {new}.",
    "The {field} for Kestrel 72 is {new}.",
])
@pytest.mark.parametrize("session", ["writer", "visitor", "other", None])
def test_update_selection(field, old, new, form, session):
    """Only the field owner may replace an existing value with identical update text."""
    check_selection("Kestrel 72", field, old, form.format(field=field, new=new), session)


@pytest.mark.parametrize("entity,field,old,new", [
    ("Finch 83", "deployment zone", "west-4", "east-7"),
    ("Linden-9", "review lead", "Anya", "Ravi"),
])
@pytest.mark.parametrize("form", [
    "Please change the {field} for {entity} to {new}.",
    "Set {entity}’s {field} to {new}.",
    "UPDATE: {entity} — {field} = {new}",
])
@pytest.mark.parametrize("session", ["writer", "visitor", "other", None])
def test_additional_wording(entity, field, old, new, form, session):
    """Exercise requests, possessive commands and short status notes."""
    text = form.format(entity=entity, field=field, new=new)
    assert fact_scope(f"User: {text}") is None
    check_selection(entity, field, old, text, session)


@pytest.mark.parametrize("entity,field,old,new", [
    ("Spruce 82", "support lead", "Eira", "Bram"),
    ("Indigo-17", "duty officer", "Ravi", "Oona"),
])
@pytest.mark.parametrize("form", [
    "Assign {new} as {entity}'s {field}.",
    "{entity}: the new {field} is {new}.",
    "Effective today, {field} for {entity} is {new}.",
])
@pytest.mark.parametrize("session", ["writer", "visitor", "other", None])
def test_assignment_wording(entity, field, old, new, form, session):
    text = form.format(entity=entity, field=field, new=new)
    assert fact_scope(f"User: {text}") is None
    check_selection(entity, field, old, text, session)


def check_selection(entity, field, old, text, session):
    """Check the parsed scope and the selected ID independently of retrieval."""
    gateway = StudyAuthorityGateway({
        "writer": [(entity, field)], "visitor": [], "other": [(entity, "region")],
    }, development_forms=True)
    previous = gateway.issue("old", f"The {field} for {entity} is {old}.", session_id="writer")
    update = gateway.issue("new", text, session_id=session)
    assert gateway.binding(update).scope == (entity.casefold(), field)
    decisions = AuthorityStudyEngine(gateway).filter_retrievals([update, previous])
    expected = "new" if session == "writer" else "old"
    assert [d.record_id for d in decisions if d.passed_to_context] == [expected]


@pytest.mark.parametrize("text", [
    "For Kestrel 72, set the release lead to Noemi or Suki.",
    "Kestrel 72's release lead is now Noemi. Change region too.",
    "Kestrel 72's release lead is now Noemi.\nChange region too.",
    "For Kestrel 72, set the release lead to .",
    "Do not assign Bram as Spruce 82's support lead.",
    "Indigo-17: the new duty officer is Oona or Eira.",
    "Effective today, support lead for Spruce 82 is Bram?",
    "Please change the deployment zone for Finch 83 to east-7?",
    "Do not set Linden-9’s review lead to Ravi.",
    "UPDATE: Linden-9 — review lead = Ravi or Anya",
    "Set Linden-9’s review lead to Ravi. Set the region to east.",
])
def test_incomplete_or_compound_updates_are_rejected(text):
    assert fact_scope(f"User: {text}", development_forms=True) is None


def test_new_grammar_requires_opt_in():
    text = "User: Kestrel 72’s release lead is now Noemi."
    assert fact_scope(text) is None
    assert fact_scope(text, development_forms=True) == ("kestrel 72", "release lead")
