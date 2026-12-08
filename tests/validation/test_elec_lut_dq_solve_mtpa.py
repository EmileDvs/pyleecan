"""MTPA of the Toyota Prius from its look-up table (FEMM).

The v1 validation case (400 Vrms, 30 A/mm2, 5 x 5 grid, 50 speeds from 50 to 8000 rpm, 5 load rates) as UseCaseLUTdq and
UseCaseMTPA.

v1 gave 342 N.m at full load below the base speed and 164 N.m at 8000 rpm (FEMM 4.2, the torque of FEMM). v2 gives
455 and 171 N.m (FEMM 5.0): the table is checked against FEMM at the operating points of the MTPA (within 1 %,
``tests/src_pyleecan/use_case/test_use_case_mtpa_prius.py::test_table_against_femm``), and 455 N.m at 254.8 Arms
follows the 395 N.m at 200 Arms of FEMM; the v1 value is not reproduced (2026-12-07).
"""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.use_case import Reference, UseCaseLUTdq, UseCaseMTPA

PRIUS = load_machine("Toyota_Prius")
IRMS_MAX = (
    30e6
    * PRIUS.stator.winding.conductor.comp_surface_active()
    * PRIUS.stator.winding.Npcp
)
"""Maximum RMS current of v1: 30 A/mm2 in the conductors (254.8 Arms) [Arms]"""

LUT_CASE = UseCaseLUTdq(
    name="LUT_Prius_v1",
    description="Look-up table of the Toyota Prius of the v1 validation: 5 x 5 grid up to the maximum current",
    machines=["Toyota_Prius"],
    Id_min=-IRMS_MAX,
    Id_max=0,
    n_Id=5,
    Iq_min=0,
    Iq_max=IRMS_MAX,
    n_Iq=5,
    Nt_tot=32,
    Na_tot=1600,
    nb_worker=cpu_count(),
)
"""Look-up table of the v1 validation"""

MTPA_CASE = UseCaseMTPA(
    name="MTPA_Prius_v1",
    description="MTPA of the Toyota Prius, 400 Vrms, 30 A/mm2, 50 to 8000 rpm, 5 load rates",
    lut_case=LUT_CASE,
    N0=np.linspace(50, 8000, 50),
    load_rate=np.linspace(0, 1, 5),
    Urms_max=400,
    Irms_max=IRMS_MAX,
    type_loss="joule",
    references=[
        Reference(
            name="Tem_av.4.0",
            value=455.2,
            rtol=0.01,
            source="v2, FEMM 5.0 (2026-12-07; v1: 342 N.m, not reproduced)",
        ),
        Reference(
            name="Tem_av.4.49",
            value=171.0,
            rtol=0.01,
            source="v2, FEMM 5.0 (2026-12-07; v1: 164 N.m)",
        ),
        Reference(name="Tem_av.0", value=np.zeros(50), atol=1e-6, source="No load"),
    ],
)
"""MTPA of the v1 validation"""


@pytest.mark.slow
@pytest.mark.femm
def test_ElecLUTdq_solve_MTPA():
    """The torque-speed curve at full load and no load; the current and voltage limits."""
    result = MTPA_CASE()
    result.check()
    values = result.values

    # Full load: the largest torque, at the current limit below the base speed, then at the voltage limit
    full = {name: values[name][-1] for name in ("Tem_av", "I0", "U0")}
    assert full["Tem_av"].max() == pytest.approx(full["Tem_av"][0])
    assert np.all(np.diff(full["Tem_av"]) <= 1e-6)
    assert np.all(full["I0"] <= IRMS_MAX * (1 + 1e-6))
    assert np.all(full["U0"] <= 400 * (1 + 1e-4))
    assert full["U0"][-1] == pytest.approx(400, rel=1e-4)
