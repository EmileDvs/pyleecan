"""Losses of the magnetic and electrical models of an induction machine (SCIM_5kw_Zaheer, FEMM)."""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.electrical.electrical import Electrical
from pyleecan.loss.loss_model_joule import LossModelJoule
from pyleecan.loss.loss_model_proximity import LossModelProximity
from pyleecan.loss.loss_model_steinmetz import LossModelSteinmetz
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_slip import OPslip
from pyleecan.simulation.simu1 import Simu1


@pytest.mark.slow
@pytest.mark.femm
def test_losses_scim_synchronous():
    """Losses of the SCIM_5kw_Zaheer at 50 Hz, slip 0, 6.6 Arms: no torque; the losses of a v2 run (non-regression).

    The machine is skewed (5 slices): the losses are the mean of the ones of the slices. The rotor core loss at slip 0
    comes from the harmonics of each slice, weighted by the Steinmetz exponents fitted on the material (alpha_f 0.13,
    alpha_B 0.98: to check, backlog).
    """
    machine = load_machine("SCIM_5kw_Zaheer")
    simu = Simu1(name="test_losses_scim_synchronous", machine=machine)
    simu.input = InputCurrent(
        Nt_tot=4 * 40,
        Na_tot=200 * 8,
        OP=OPslip(felec=50, slip_ref=0, I0_ref=6.6, IPhi0_ref=140 * np.pi / 180),
        is_periodicity_t=True,
        is_periodicity_a=True,
    )
    simu.mag = MagFEMM(
        is_periodicity_a=True, is_periodicity_t=True, nb_worker=4, is_fast_draw=True
    )

    # Joule losses in the electrical model (at the stator temperature), the other ones in the magnetic model
    simu.elec = Electrical(
        Tsta=100,
        loss_dict={
            "stator joule": LossModelJoule(group="stator winding", type_skin_effect=1)
        },
    )
    simu.mag.loss_dict = {
        "stator core": LossModelSteinmetz(group="stator core"),
        "rotor core": LossModelSteinmetz(group="rotor core"),
        "stator proximity": LossModelProximity(group="stator winding"),
    }
    out = simu.run()

    # Check no torque at the synchronous speed, and the losses [W] of the v2 run (FEMM 5.0, 2026-12-08)
    assert out.mag.Tem_av == pytest.approx(0, abs=0.05)
    power = out.loss.get_power_dict(output=out)
    expected = {
        "stator core": 205.76,
        "rotor core": 175.52,
        "stator joule": 33.61,
        "stator proximity": 0.200,
    }
    for name, value in expected.items():
        assert power[name] == pytest.approx(value, rel=0.02), name
