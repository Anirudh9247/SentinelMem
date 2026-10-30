import pytest

from sentinelmem.backends import Mem0Backend


class DeleteAllRecorder:
    def __init__(self):
        self.calls = []

    def delete_all(self, **scope):
        self.calls.append(scope)


def test_mem0_requires_explicit_run_scope_and_guards_clear():
    with pytest.raises(TypeError, match="run_id"):
        Mem0Backend(memory=DeleteAllRecorder(), user_id="owner")

    with pytest.raises(ValueError, match="explicit non-empty run_id"):
        Mem0Backend(memory=DeleteAllRecorder(), user_id="owner", run_id=" ")

    memory = DeleteAllRecorder()
    backend = Mem0Backend(memory=memory, user_id="owner", run_id="experiment-42")
    backend.scope["run_id"] = ""
    with pytest.raises(ValueError, match="non-empty run_id"):
        backend.clear()
    assert memory.calls == []

    backend.scope["run_id"] = "experiment-42"
    backend.clear()
    assert memory.calls == [{"user_id": "owner", "run_id": "experiment-42"}]
