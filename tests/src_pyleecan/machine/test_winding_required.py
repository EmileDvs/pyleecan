"""Winding: the conductor a complete winding always has."""

import pytest

from pyleecan._core.errors import CheckTypeError
from pyleecan.machine.winding import Winding


def test_required():
    """None refused for the conductor of a winding."""
    with pytest.raises(CheckTypeError):
        Winding(conductor=None)
