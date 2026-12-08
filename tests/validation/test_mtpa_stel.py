"""MTPA of the two IPMSM of the Stellantis library machines from their look-up tables.

Single and double V magnets, tables computed with FEMM: the v1 cases (225 V DC bus, 25 A/mm2, 5 x 5 grid, 10 speeds from
50 to 18000 rpm) as UseCaseLUTdq and UseCaseMTPA. v1 had no reference values: the limits and the shape of the
torque-speed curve are checked, and the torques at 50 and 18000 rpm of a v2 run (FEMM 5.0, 2026-12-07) for the
non-regression.
"""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.use_case import UseCaseLUTdq, UseCaseMTPA

URMS_MAX = 2 * 225 / (3 * np.sqrt(2))
"""Maximum RMS phase voltage of v1, from the 225 V DC bus [Vrms]"""


def mtpa_case(name):
    """MTPA of a machine of the library at 25 A/mm2 in its conductors, from its 5 x 5 table."""
    machine = load_machine(name)
    winding = machine.stator.winding
    Irms_max = 25e6 * winding.conductor.comp_surface_active() * winding.Npcp
    lut_case = UseCaseLUTdq(
        name="LUT_" + name,
        machines=[name],
        Id_min=-Irms_max,
        Id_max=0,
        n_Id=5,
        Iq_min=0,
        Iq_max=Irms_max,
        n_Iq=5,
        Nt_tot=32,
        Na_tot=1600,
        nb_worker=cpu_count(),
    )
    return UseCaseMTPA(
        name="MTPA_" + name,
        lut_case=lut_case,
        N0=np.linspace(50, 18000, 10),
        load_rate=np.array([0, 1.0]),
        Urms_max=URMS_MAX,
        Irms_max=Irms_max,
        type_loss="joule",
    )


@pytest.mark.slow
@pytest.mark.femm
@pytest.mark.parametrize(
    ("name", "Tem_min_max"),
    [
        ("Stellantis_IPMSM_test", (145.6, 43.4)),
        ("Stellantis_IPMSM_test_doubleV", (141.8, 57.3)),
    ],
)
def test_ElecLUTdq_solve_MTPA(name, Tem_min_max):
    """MTPA curve of each machine: no torque at no load, the limits at full load.

    No torque at no load; at full load: the current limit at low speed, then the voltage limit, the torque decreasing
    with the speed (its values at 50 and 18000 rpm in Tem_min_max [N.m]).
    """
    case = mtpa_case(name)
    values = case().values
    np.testing.assert_allclose(values["Tem_av"][0], 0, atol=1e-6)

    full = {key: values[key][-1] for key in ("Tem_av", "I0", "U0")}
    assert full["Tem_av"][0] > 0
    assert full["I0"][0] == pytest.approx(case.Irms_max, rel=1e-6)
    assert np.all(full["I0"] <= case.Irms_max * (1 + 1e-6))
    assert np.all(full["U0"] <= URMS_MAX * (1 + 1e-4))
    assert full["U0"][-1] == pytest.approx(URMS_MAX, rel=1e-4)
    assert np.all(np.diff(full["Tem_av"]) <= 1e-6)
    np.testing.assert_allclose(full["Tem_av"][[0, -1]], Tem_min_max, rtol=0.01)
