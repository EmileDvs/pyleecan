"""OPdq: the voltage set by its magnitude and phase."""

import numpy as np
import pytest

from pyleecan.simulation.op_dq import OPdq


@pytest.mark.parametrize("U0, UPhi0", [(100, 0.3), (230, -1.2), (0, 0.5)])
def test_set_U0_UPhi0(U0, UPhi0):
    """The voltage given by U0 and UPhi0 gives Ud, Uq, and back the same U0 and UPhi0."""
    op = OPdq()
    op.set_U0_UPhi0(U0, UPhi0)

    # Check the d and q voltages
    assert op.Ud_ref == pytest.approx(U0 * np.cos(UPhi0))
    assert op.Uq_ref == pytest.approx(U0 * np.sin(UPhi0))

    # Check the magnitude and phase read back (phase modulo 2*pi, none for a null voltage)
    U_dict = op.get_U0_UPhi0()
    assert U_dict["U0"] == pytest.approx(U0)
    if U0 != 0:
        assert np.exp(1j * U_dict["UPhi0"]) == pytest.approx(np.exp(1j * UPhi0))
