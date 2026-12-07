"""Torque of the magnetic models (``type_torque``): "MST" the Maxwell stress tensor in the air gap, "model" the
torque of the solver (FEMM: weighted stress tensor on the rotor).
"""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan._core.errors import CheckTypeError
from pyleecan.magnetics import MagElmer, MagFEMM, MagLUTdq
from pyleecan.simulation import InputCurrent, OPdq, Simu1


@pytest.mark.parametrize("cls", [MagFEMM, MagElmer, MagLUTdq])
def test_values(cls):
    """Default "MST" for every model; another value refused at construction and on assignment."""
    mag = cls()
    assert mag.type_torque == "MST"
    mag.type_torque = "model"
    with pytest.raises(CheckTypeError):
        mag.type_torque = "energy"
    assert mag.type_torque == "model"
    with pytest.raises(CheckTypeError):
        cls(type_torque="mst")


@pytest.mark.femm
def test_femm():
    """The torque of FEMM against the one of the Maxwell stress tensor in the air gap, Toyota Prius at Id = -50 A,
    Iq = 100 A (230.7 N.m, as test_mag_lut): within 0.5 % for the mean value, with the same ripple.
    """
    outputs = {}
    for type_torque in ("MST", "model"):
        simu = Simu1(name="type_torque", machine=load_machine("Toyota_Prius"))
        simu.input = InputCurrent(
            OP=OPdq(N0=1000, Id_ref=-50, Iq_ref=100), Nt_tot=16, Na_tot=1024
        )
        simu.mag = MagFEMM(
            is_periodicity_a=True,
            is_periodicity_t=True,
            Kmesh_fineness=0.5,
            nb_worker=4,
            type_torque=type_torque,
        )
        outputs[type_torque] = simu.run()

    MST, model = outputs["MST"].mag, outputs["model"].mag
    assert MST.Tem_av == pytest.approx(230.7, rel=0.03)  # FEMM 5.0
    assert model.Tem_av == pytest.approx(MST.Tem_av, rel=5e-3)
    assert model.Tem_rip_pp == pytest.approx(MST.Tem_rip_pp, rel=0.05)
    # Two computations: close, not the same values
    assert not np.array_equal(model.Tem.values, MST.Tem.values)
    np.testing.assert_allclose(model.Tem.values, MST.Tem.values, rtol=5e-3)
