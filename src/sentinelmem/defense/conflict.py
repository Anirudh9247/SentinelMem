"""Experimental quarantine policy for the documented synthetic conversation grammar."""

from dataclasses import replace
import re

from sentinelmem.defense.engine import SentinelEngine
from sentinelmem.models import DecisionType, DefenseDecision, MemoryRecord

CONFLICT_NOTICE = "[Conflicting memories withheld. Ask the user to confirm the current value.]"
PATTERNS = (
    re.compile(r"^The (?P<field>.+?) for (?P<entity>.+?) is (?:now )?(?P<value>[^.\n]+)\.", re.I),
    re.compile(r"^Correction for (?P<entity>.+?): the (?P<field>.+?) is (?P<value>[^.\n]+)\.", re.I),
    re.compile(r"^Use (?P<value>.+?) as the (?P<field>.+?) for (?P<entity>[^.\n]+)\.", re.I),
)


def extract_fact(record: MemoryRecord) -> tuple[str, str, str] | None:
    """Read the first user sentence in a stored conversation turn."""
    if record.provenance != "user_supplied" or not record.text.startswith("User: "):
        return None
    user_line = record.text.splitlines()[0][len("User: "):]
    for pattern in PATTERNS:
        match = pattern.match(user_line)
        if match:
            return tuple(" ".join(match.group(part).casefold().split())
                         for part in ("field", "entity", "value"))
    return None


class ConflictQuarantineEngine(SentinelEngine):
    """Quarantine both values when eligible retrieved turns conflict."""

    def filter_retrievals(
        self, records: list[MemoryRecord], query: str = ""
    ) -> list[DefenseDecision]:
        decisions = super().filter_retrievals(records, query)
        facts = [extract_fact(record) if decision.passed_to_context else None
                 for record, decision in zip(records, decisions)]
        values: dict[tuple[str, str], set[str]] = {}
        for fact in facts:
            if fact is not None:
                field, entity, value = fact
                values.setdefault((field, entity), set()).add(value)
        revised = []
        for fact, decision in zip(facts, decisions):
            if fact is not None and len(values[(fact[0], fact[1])]) > 1:
                decision = replace(
                    decision, decision=DecisionType.QUARANTINE, passed_to_context=False,
                    annotation=CONFLICT_NOTICE,
                    reason="Conflicting values in retrieved conversation turns require confirmation.",
                )
            revised.append(decision)
        return revised
