"""Efficiency map of the Toyota Prius motor.

After the one of "Electromagnetic Analysis and Design Methodology for Permanent Magnet Motors Using MotorAnalysis-PM
Software" (https://www.mdpi.com/2075-1702/7/4/75), with the settings of the v1 validation: 153 Vrms, 27 A/mm2, a 5 x 5
table with its mesh solutions and losses (FEMM), 50 speeds from 500 to 6000 rpm, 7 load rates. References of v2
(non-regression; v1 checked no value).
"""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.use_case import UseCaseEfficiencyMap, UseCaseLUTdq, UseCaseMTPA


@pytest.mark.femm
@pytest.mark.very_slow
def test_efficiency_map(tmp_path):
    """Torque, efficiency and losses of the map; the map of the dq plane at 1200 rpm."""
    # Calculate the current limit of 27 A/mm2 [Arms]
    winding = load_machine("Toyota_Prius").stator.winding
    i_max = 27e6 * winding.conductor.comp_surface_active() * winding.Npcp

    # Table of the flux linkages and losses, on the quarter of the dq plane of the current limit
    lut_case = UseCaseLUTdq(
        name="LUT_eff_Toyota_Prius",
        machines=["Toyota_Prius"],
        Id_min=-i_max,
        Id_max=0,
        n_Id=5,
        Iq_min=0,
        Iq_max=i_max,
        n_Iq=5,
        Nt_tot=40,
        Na_tot=1600,
        nb_worker=cpu_count(),
        is_get_meshsolution=True,
        is_loss=True,
        save_path=str(tmp_path / "LUT_eff_Toyota_Prius.json"),
    )

    # MTPA with its magnetic losses, the stator winding at 120 degC
    mtpa_case = UseCaseMTPA(
        name="MTPA_eff_Toyota_Prius",
        lut_case=lut_case,
        N0=np.linspace(500, 6000, 50),
        load_rate=np.linspace(1 / 7, 1, 7),
        Urms_max=153,
        Irms_max=i_max,
        Tsta=120,
    )

    # Map in the torque-speed plane on the points of the MTPA
    case = UseCaseEfficiencyMap(
        name="Efficiency_map_Toyota_Prius",
        mtpa_case=mtpa_case,
        N0_dq=np.array([1200.0]),
    )
    values = case().values
    assert i_max == pytest.approx(229.29, rel=1e-4)

    # Full load: the torque and efficiency at 500, 1622, 2744, 3866 and 6000 rpm
    index = [0, 10, 20, 30, 49]
    np.testing.assert_allclose(
        values["Tem_av"][-1, index], [427.4, 374.4, 189.6, 126.0, 76.5], rtol=2e-3
    )
    np.testing.assert_allclose(
        values["efficiency"][-1, index],
        [0.7373, 0.8836, 0.9283, 0.9355, 0.9297],
        atol=2e-3,
    )

    # Best efficiency: 97.6 % at 2520 rpm, 60 N.m
    best = values["efficiency"].argmax()
    assert values["efficiency"].max() == pytest.approx(0.9757, abs=2e-3)
    assert values["N0"].flat[best] == pytest.approx(2520.4, rel=1e-3)
    assert values["Tem_av"].flat[best] == pytest.approx(60.1, rel=0.02)

    # Losses at full load, 500 and 6000 rpm [W]
    expected = {
        "stator joule": [7911.6, 2640.1],
        "stator core": [58.4, 883.2],
        "stator proximity": [1.7, 84.4],
        "rotor core": [0.1, 20.2],
        "rotor magnets": [0.6, 4.7],
    }
    assert set(values["losses"]) == set(expected)
    for name, losses in expected.items():
        np.testing.assert_allclose(
            values["losses"][name][-1, [0, -1]],
            losses,
            rtol=0.02,
            atol=0.1,
            err_msg=name,
        )

    # Maps: efficiency in the torque-speed plane, efficiency and core losses in the dq plane
    case.plot_map(
        values, is_show_fig=False, levels=[0.8, 0.85, 0.9, 0.92, 0.94, 0.95, 0.96, 0.97]
    )
    case.plot_dq_map(values, "efficiency", is_show_fig=False)
    case.plot_dq_map(values, "stator core", is_show_fig=False)
