import argparse

import pytest

from sentinelmem.cli import _positive_int


@pytest.mark.parametrize("value", ["0", "-1"])
def test_cli_top_k_rejects_non_positive_values(value):
    with pytest.raises(argparse.ArgumentTypeError, match="positive integer"):
        _positive_int(value)


def test_cli_top_k_accepts_positive_value():
    assert _positive_int("3") == 3
