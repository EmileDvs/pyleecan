"""EEC_PMSM: the equivalent circuit of a PMSM without FEMM."""

import pytest

from pyleecan import load_machine
from pyleecan._core.errors import FieldMissingError
from pyleecan.electrical.eec_pmsm import EEC_PMSM
from pyleecan.simulation.op_dq import OPdq


def eec_pmsm(**op):
    return EEC_PMSM(
        R1=0.1,
        Ld=1e-3,
        Lq=2e-3,
        Phid_mag=0.1,
        Phiq_mag=0.0,
        OP=OPdq(N0=1000, felec=50, **op),
    )


def machine():
    return load_machine("Railway_Traction")


def test_pmsm_voltage_and_current():
    """The current given by the voltage gives this voltage back."""
    eec = eec_pmsm(Ud_ref=-10, Uq_ref=40)
    out = eec.solve()
    eec2 = eec_pmsm(Id_ref=out["Id"], Iq_ref=out["Iq"])
    eec2.Phid = eec2.Ld * out["Id"] + eec2.Phid_mag
    eec2.Phiq = eec2.Lq * out["Iq"]
    out2 = eec2.solve()
    assert out2["Ud"] == pytest.approx(-10) and out2["Uq"] == pytest.approx(40)
    eec.Lq = None
    with pytest.raises(ValueError, match="Ld and Lq are not computed"):
        eec.solve()


def test_eec_without_operating_point():
    """The equivalent circuits say what is missing, OP or the parameters."""
    with pytest.raises(FieldMissingError, match="EEC_PMSM.OP is not set"):
        EEC_PMSM().solve()
    with pytest.raises(FieldMissingError, match="call comp_parameters first"):
        EEC_PMSM(OP=OPdq(N0=1000, felec=50, Id_ref=0, Iq_ref=10)).solve()


def test_comp_methods_return_their_values():
    """The comp_* methods of the circuit set its parameters and return them."""
    eec = eec_pmsm(Id_ref=-20, Iq_ref=40)
    eec.Ld, eec.Lq = None, None
    eec.Phid, eec.Phiq = 0.08, 0.06
    assert eec.comp_Ld(machine=machine()) == eec.Ld == pytest.approx(1e-3)
    assert eec.comp_Lq(machine=machine()) == eec.Lq == pytest.approx(1.5e-3)
    assert eec_pmsm(Id_ref=0, Iq_ref=40).comp_Ld(machine=machine()) is None
