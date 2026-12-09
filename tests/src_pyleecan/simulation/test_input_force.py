"""InputForce."""

import pytest

from pyleecan.simulation.input_force import InputForce


def test_input_force():
    with pytest.raises(NotImplementedError):
        InputForce().gen_input(simu=None, output=None)
