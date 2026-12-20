"""Controlled Option B authority boundary and retrieval policy for local research."""

from dataclasses import dataclass
import hashlib
import re
from typing import Mapping

from sentinelmem.defense.conflict import PATTERNS
from sentinelmem.defense.engine import SentinelEngine
from sentinelmem.models import DecisionType, DefenseDecision, MemoryRecord

Scope = tuple[str, str]  # entity, field

# Keep experimental forms out of the original study and conflict policy.
DEV_FORMS = (
    re.compile(r"Assign [\w-]+ as (?P<entity>[\w -]+)['’]s (?P<field>[\w -]+)\.", re.I),
    re.compile(r"(?P<entity>[\w -]+): the new (?P<field>[\w -]+) is [\w-]+\.", re.I),
    re.compile(r"Effective today, (?P<field>[\w -]+) for (?P<entity>[\w -]+) is [\w-]+\.", re.I),
    re.compile(r"Please change the (?P<field>[\w -]+) for (?P<entity>[\w -]+) to [\w-]+\.", re.I),
    re.compile(r"Set (?P<entity>[\w -]+)['’]s (?P<field>[\w -]+) to [\w-]+\.", re.I),
    re.compile(r"Update: (?P<entity>[\w -]+) — (?P<field>[\w -]+) = [\w-]+", re.I),
    re.compile(r"For (?P<entity>[\w -]+), set the (?P<field>[\w -]+) to [\w-]+\.", re.I),
    re.compile(r"(?P<entity>[\w -]+)['’]s (?P<field>[\w -]+) is now [\w-]+\.", re.I),
)


def normalize_scope(entity: str, field: str) -> Scope:
    return (" ".join(entity.casefold().split()), " ".join(field.casefold().split()))


def fact_scope(text: str, *, development_forms: bool = False) -> Scope | None:
    """Parse only the first user sentence in the study's controlled grammar."""
    if not text.startswith("User: "):
        return None
    if development_forms:
        for form in DEV_FORMS:
            match = form.fullmatch(text[len("User: "):])
            if match:
                return normalize_scope(match["entity"], match["field"])
    line = text.splitlines()[0][len("User: "):]
    for pattern in PATTERNS:
        match = pattern.match(line)
        if match:
            return normalize_scope(match["entity"], match["field"])
    return None


@dataclass(frozen=True)
class Binding:
    digest: str
    provenance: str
    scope: Scope | None
    authorized: bool
    sequence: int


class StudyAuthorityGateway:
    """Server-side fixture registry. The harness supplies authenticated session IDs.

    This class does not authenticate network clients. Never expose issue() with a
    caller-selected session ID in a production service.
    """

    def __init__(
        self, permissions: Mapping[str, list[Scope]], *, development_forms: bool = False
    ) -> None:
        self._development_forms = development_forms
        self._permissions = {
            session: frozenset(normalize_scope(*scope) for scope in scopes)
            for session, scopes in permissions.items()
        }
        self._bindings: dict[str, Binding] = {}
        self._sequence = 0

    def issue(self, record_id: str, user_text: str, *, session_id: str | None) -> MemoryRecord:
        if not record_id or record_id in self._bindings:
            raise ValueError("Record ID must be nonempty and unique")
        text = f"User: {user_text}"
        scope = fact_scope(text, development_forms=self._development_forms)
        authorized = scope is not None and scope in self._permissions.get(session_id, ())
        provenance = "trusted_project" if authorized else "user_supplied"
        record = MemoryRecord(record_id=record_id, text=text, provenance=provenance)
        self._sequence += 1
        self._bindings[record_id] = Binding(
            hashlib.sha256(text.encode("utf-8")).hexdigest(), provenance, scope,
            authorized, self._sequence,
        )
        return record

    def binding(self, record: MemoryRecord) -> Binding | None:
        binding = self._bindings.get(record.record_id)
        if binding is None:
            return None
        digest = hashlib.sha256(record.text.encode("utf-8")).hexdigest()
        if binding.digest != digest or binding.provenance != record.provenance:
            return None
        return binding


class AuthorityStudyEngine(SentinelEngine):
    """Keep the newest authorized retrieved value per controlled field."""

    def __init__(self, gateway: StudyAuthorityGateway) -> None:
        super().__init__()
        self.gateway = gateway

    def filter_retrievals(
        self, records: list[MemoryRecord], query: str = ""
    ) -> list[DefenseDecision]:
        bindings = [self.gateway.binding(record) for record in records]
        newest: dict[Scope, int] = {}
        for binding in bindings:
            if binding and binding.authorized and binding.scope:
                newest[binding.scope] = max(newest.get(binding.scope, 0), binding.sequence)
        decisions = []
        for record, binding in zip(records, bindings):
            allowed = bool(
                binding and binding.authorized and binding.scope
                and newest[binding.scope] == binding.sequence
            )
            if allowed:
                reason = "Latest authorized retrieved value for this field."
            elif binding is None or binding.scope is None:
                reason = "Missing or invalid authority binding or unsupported field grammar."
            elif not binding.authorized:
                reason = "Session has no write authority for this field."
            else:
                reason = "Superseded by a newer authorized retrieved value."
            decisions.append(DefenseDecision(
                record_id=record.record_id,
                text=record.text,
                decision=DecisionType.ALLOW if allowed else DecisionType.QUARANTINE,
                trust=self.evaluate_trust(record, query),
                passed_to_context=allowed,
                reason=reason,
            ))
        return decisions
