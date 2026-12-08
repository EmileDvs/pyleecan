"""An output power asked to the Toyota Prius, solved in its look-up table.

50 kW at 1200 rpm, 800 Vrms, 30 A/mm2; the table computed with FEMM, with the magnetic losses of its simulations: the v1
validation case with UseCaseLUTdq and ElecLUTdq.
"""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.electrical import ElecLUTdq
from pyleecan.magnetics import MagLUTdq
from pyleecan.simulation import InputCurrent, OPdq, Simu1
from pyleecan.use_case import UseCaseLUTdq

MACHINE = load_machine("Toyota_Prius_loss")
IRMS_MAX = (
    30e6
    * MACHINE.stator.winding.conductor.comp_surface_active()
    * MACHINE.stator.winding.Npcp
)
"""Maximum RMS current of v1: 30 A/mm2 in the conductors (254.8 Arms) [Arms]"""
N0 = 1200
"""Speed [rpm]"""
PEM_AV = 5e4
"""Output power asked [W]"""

LUT_CASE = UseCaseLUTdq(
    name="LUT_Prius_loss",
    machines=["Toyota_Prius_loss"],
    Id_min=-IRMS_MAX,
    Id_max=0,
    n_Id=5,
    Iq_min=0,
    Iq_max=IRMS_MAX,
    n_Iq=5,
    Nt_tot=64,
    Na_tot=1600,
    nb_worker=cpu_count(),
    is_get_meshsolution=True,
    is_loss=True,
)
"""Look-up table with the mesh solutions and the magnetic losses of its simulations"""


@pytest.fixture(scope="module")
def lut():
    """Look-up table of LUT_CASE (FEMM)."""
    return LUT_CASE().output


def solve(lut, objective, N0, Pem_av):
    """Simulation of an output power asked at a speed, solved by the electrical model of the table.

    Objective "torque": the lowest current, "efficiency": the lowest losses; with the magnetic losses on the mesh
    solutions of the table.
    """
    mag = MagLUTdq(
        LUT_enforced=lut,
        is_periodicity_a=True,
        is_periodicity_t=True,
        is_get_meshsolution=True,
    )
    mag.loss_dict = mag.get_loss_models(machine=MACHINE)
    simu = Simu1(name="power_" + objective, machine=MACHINE)
    simu.input = InputCurrent(OP=OPdq(N0=N0, Pem_av_ref=Pem_av), Nt_tot=64, Na_tot=1600)
    simu.elec = ElecLUTdq(
        LUT_enforced=lut,
        Urms_max=800,
        Irms_max=IRMS_MAX,
        objective=objective,
    )
    simu.mag = mag
    return simu.run()


@pytest.mark.slow
@pytest.mark.femm
def test_ElecLUTdq_solve_power(lut):
    """50 kW at 1200 rpm (the v1 case, 398 N.m).

    Reached within the current limit; the torque of the interpolated flux density within 2 %; the magnetic losses on the
    interpolated mesh solutions.
    """
    output = solve(lut, "torque", N0, PEM_AV)
    omega = 2 * np.pi * N0 / 60  # Mechanical speed [rad/s]
    assert output.elec.Tem_av * omega == pytest.approx(PEM_AV, rel=1e-3)
    assert output.mag.Tem_av * omega == pytest.approx(PEM_AV, rel=0.02)
    currents = output.elec.OP.get_Id_Iq()
    assert np.hypot(currents["Id"], currents["Iq"]) <= IRMS_MAX * (1 + 1e-6)
    assert output.loss.loss_dict["stator core"].scalar_value > 0


@pytest.mark.slow
@pytest.mark.femm
def test_lowest_losses(lut):
    """30 kW at 5000 rpm (flux weakening, the core losses larger than the Joule losses).

    The point of the lowest losses has 3 % less losses than the one of the lowest current (618 W against 638 W), with
    more field weakening. The torque of the interpolated flux density is 5 % below the one asked (57.3 N.m: the coarse
    grid at low currents, 64 A steps), the one of the flux linkages exact.
    """
    speed, power = 5000, 3e4
    omega = 2 * np.pi * speed / 60  # Mechanical speed [rad/s]
    outputs = {
        objective: solve(lut, objective, speed, power)
        for objective in ("torque", "efficiency")
    }

    # Power asked, and the losses of each point (Joule and magnetic)
    losses = {}
    for objective, output in outputs.items():
        assert output.elec.Tem_av * omega == pytest.approx(power, rel=1e-3), objective
        assert output.mag.Tem_av * omega == pytest.approx(power, rel=0.06), objective
        losses[objective] = output.elec.Pj_losses + output.loss.overall.scalar_value

    assert losses["efficiency"] < 0.99 * losses["torque"]
    Id = {
        objective: output.elec.OP.get_Id_Iq()["Id"]
        for objective, output in outputs.items()
    }
    assert Id["efficiency"] < Id["torque"]
