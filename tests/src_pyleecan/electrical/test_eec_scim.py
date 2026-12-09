"""EEC_SCIM: the equivalent circuit of a SCIM without FEMM."""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan._core.errors import FieldMissingError
from pyleecan.electrical.eec_scim import EEC_SCIM
from pyleecan.simulation.op_slip import OPslip


def eec_scim(**op):
    return EEC_SCIM(
        R1=0.5,
        R2=0.4,
        L1=1e-3,
        L2=2e-3,
        Rfe=1e12,
        K21I=1.0,
        Lm_table=np.array([0.05, 0.05]),
        Im_table=np.array([0.0, 100.0]),
        OP=OPslip(felec=50, **op),
    )


def machine():
    return load_machine("Railway_Traction")


@pytest.mark.parametrize("slip", [0, 0.03])
def test_scim_voltage_and_current(slip):
    eec = eec_scim(U0_ref=200, slip_ref=slip)
    eec.Lm = 0.05
    if slip == 0:
        eec.R2 = None  # Not used at synchronous speed
    assert eec.solve_elementary() == pytest.approx(0)


def test_scim_solve():
    """The current given by the voltage gives this voltage back."""
    eec = eec_scim(U0_ref=200, slip_ref=0.03)
    out = eec.solve()
    current = complex(out["Id"], out["Iq"])
    assert abs(current) > 0 and abs(out["Ir"]) > 0
    eec2 = eec_scim(I0_ref=abs(current), IPhi0_ref=np.angle(current), slip_ref=0.03)
    out2 = eec2.solve()
    assert out2["Ud"] == pytest.approx(200) and out2["Uq"] == pytest.approx(0, abs=1e-6)
    eec2.comp_joule_losses(out2, machine=machine())
    assert out2["Pj_losses"] == pytest.approx(
        3 * (0.5 * abs(eec2.I1) ** 2 + 0.4 * abs(eec2.I2) ** 2)
    )


def test_scim_needs_its_tables():
    eec = eec_scim(U0_ref=200, slip_ref=0.03)
    eec.Lm_table = None
    with pytest.raises(ValueError, match="Lm_table and Im_table are not computed"):
        eec.solve()


def test_eec_without_operating_point():
    """The equivalent circuit says the operating point is missing."""
    with pytest.raises(FieldMissingError, match="EEC_SCIM.OP is not set"):
        EEC_SCIM().solve_elementary()


def test_comp_methods_return_their_values():
    """The comp_* methods of the circuit set its parameters and return them."""
    scim = eec_scim(U0_ref=200, slip_ref=0.03)
    scim.K21Z = None
    R2 = scim.comp_R2(R2_ref=None, machine=machine())
    assert (scim.K21Z, scim.K21I) == scim.comp_K21(machine=machine())
    assert R2 == scim.R2 > 0
    assert scim.comp_R1(machine=machine()) == scim.R1 > 0
    assert scim.comp_L1(1e-3) == scim.L1 == pytest.approx(1e-3)
    assert scim.comp_L2(2e-3) == scim.L2 == pytest.approx(2e-3)
