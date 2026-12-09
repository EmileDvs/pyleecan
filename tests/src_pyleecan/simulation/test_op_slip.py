"""OPslip: the voltage set by its magnitude and phase."""

import numpy as np
import pytest

from pyleecan.simulation.op_slip import OPslip


def test_set_U0_UPhi0():
    """The voltage given by U0 and UPhi0 gives Ud, Uq, and back the same U0 and UPhi0."""
    op = OPslip()
    op.set_U0_UPhi0(100, 0.3)

    assert op.get_U0_UPhi0() == {"U0": 100, "UPhi0": 0.3}
    U_dict = op.get_Ud_Uq()
    assert U_dict["Ud"] == pytest.approx(100 * np.cos(0.3))
    assert U_dict["Uq"] == pytest.approx(100 * np.sin(0.3))
