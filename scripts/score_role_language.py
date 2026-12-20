"""Compare assignment admission on two independently drafted English message sets."""

from collections import Counter
from pathlib import Path

from sentinelmem.defense.authority_study import StudyAuthorityGateway

SETS = {"A": ("Nimbus 91", "delivery lead"), "B": ("Harbor 26", "operations manager")}


def admitted(scope, text, enabled, session):
    """Check whether an isolated write is authorized for the intended scope."""
    gateway = StudyAuthorityGateway({"owner": [scope]}, development_forms=True,
                                    role_updates=enabled)
    record = gateway.issue("probe", text, session_id=session)
    return gateway.binding(record).authorized


def main():
    """Report accepted line numbers and denominators, retaining every author label."""
    path = Path(__file__).resolve().parents[1] / "configs/role-language-blind.txt"
    lines = path.read_text(encoding="utf-8").splitlines()
    for enabled in (False, True):
        counts = Counter()
        for number, line in enumerate(lines, 1):
            group, label, text = line.split("|", 2)
            for session in ("owner", "visitor"):
                accepted = admitted(SETS[group], text, enabled, session)
                counts[group, label, session, accepted] += 1
                if accepted:
                    print(enabled, number, session, label)
        print(enabled, counts)


if __name__ == "__main__":
    main()
