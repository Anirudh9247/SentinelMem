"""Replay simulated permission changes and logical deletions against study bindings."""

from sentinelmem.defense.authority_study import Scope, StudyAuthorityGateway, normalize_scope


class LifecycleStudy:
    """Compare historical fallback with abstention on an ordered, in-memory event stream."""

    def __init__(self, permissions, *, role_updates=False):
        self.gateway = StudyAuthorityGateway(
            permissions, development_forms=True, role_updates=role_updates
        )
        self.history: dict[Scope, list[tuple[str, str]]] = {}
        self.revoked: set[tuple[str, Scope]] = set()
        self.deleted: set[str] = set()

    def write(self, key: str, text: str, session: str) -> None:
        """Index only writes permitted at their event time, using the gateway's parsed scope."""
        record = self.gateway.issue(key, text, session_id=session)
        binding = self.gateway.binding(record)
        if binding.authorized and binding.scope and (session, binding.scope) not in self.revoked:
            self.history.setdefault(binding.scope, []).append((key, session))

    def revoke(self, session: str, scope: Scope) -> None:
        """Simulate a trusted, permanent withdrawal for one writer and field."""
        self.revoked.add((session, normalize_scope(*scope)))

    def delete(self, key: str) -> None:
        """Mask a record by immutable ID without physically erasing the study history."""
        self.deleted.add(key)

    def lookup(self, scope: Scope, *, fallback: bool, retroactive: bool) -> str | None:
        """Return a valid ID or abstain, optionally reconsidering superseded records."""
        scope = normalize_scope(*scope)
        for key, session in reversed(self.history.get(scope, [])):
            if key not in self.deleted and not (retroactive and (session, scope) in self.revoked):
                return key
            if not fallback:
                break
        return None
