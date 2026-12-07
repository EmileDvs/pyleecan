"""UseCaseEfficiencyMap: the maps of the Toyota Prius (400 Vrms, 200 Arms) on its table stored in tests/data/lut
(without FEMM, the Joule losses only), and with the magnetic losses of a small table computed with FEMM.
"""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan.use_case import UseCaseEfficiencyMap, UseCaseLUTdq
from tests.data.lut import prius_lut

N0 = np.array([500.0, 2000, 4000, 6000])
"""Speeds of the map [rpm]"""
LOAD_RATE = np.array([0.25, 0.5, 1.0])
"""Load rates of the map"""


def map_case(**kwargs):
    """Map of the Toyota Prius on the stored table at 4 speeds and 3 load rates, a map of the dq plane at 1000 and
    6000 rpm.
    """
    return UseCaseEfficiencyMap(
        **{
            "name": "Map_Prius",
            "lut_dq": prius_lut(),
            "N0": N0,
            "load_rate": LOAD_RATE,
            "Urms_max": 400,
            "Irms_max": 200,
            "interp_method": "spline",
            "is_loss": False,  # The stored table has no mesh solutions
            "N0_dq": np.array([1000.0, 6000.0]),
            "n_dq": 41,
        }
        | kwargs
    )


@pytest.fixture(scope="module")
def case_values():
    """The use case and its values."""
    case = map_case()
    return case, case().values


def test_powers(case_values):
    """By load rate and speed: the output power, the Joule losses only, the input power and the efficiency."""
    _, values = case_values
    shape = (LOAD_RATE.size, N0.size)
    for name in ("P_out", "P_loss", "P_in", "efficiency", "Pmag_losses"):
        assert values[name].shape == shape, name
    assert list(values["losses"]) == ["stator joule"]

    omega = 2 * np.pi * values["N0"] / 60  # Mechanical speed [rad/s]
    np.testing.assert_allclose(values["P_out"], values["Tem_av"] * omega)
    np.testing.assert_allclose(values["P_loss"], values["Pj_losses"])
    np.testing.assert_allclose(values["P_in"], values["P_out"] + values["Pj_losses"])
    np.testing.assert_allclose(values["efficiency"], values["P_out"] / values["P_in"])
    np.testing.assert_array_equal(values["Pmag_losses"], 0)

    # The Joule losses grow with the current: at a speed, the efficiency drops with the load (Joule losses only)
    assert np.all(np.diff(values["efficiency"][:, 0]) < 0)
    assert 0.8 < values["efficiency"].min() and values["efficiency"].max() < 1


def test_dq_maps(case_values):
    """At 1000 and 6000 rpm, on 41 x 41 currents of the table: the largest feasible torque, the one of the MTPA."""
    case, values = case_values
    low, high = values["dq_maps"]
    assert (low["N0"], high["N0"]) == (1000.0, 6000.0)
    assert low["Tem"].shape == (41, 41)
    np.testing.assert_allclose(low["Id"][0, [0, -1]], [-200, 0])

    # Below the base speed: the current limit only, the largest torque within 0.5 % of the MTPA (395.3 N.m)
    assert np.nanmax(np.where(low["is_feasible"], low["Tem"], np.nan)) == pytest.approx(
        values["Tem_av"][-1, 0], rel=5e-3
    )
    assert np.all(low["is_feasible"] == (low["I"] <= 200))

    # Above: the voltage limit, fewer feasible currents, the largest torque near the one of the MTPA at 6000 rpm
    assert high["is_feasible"].sum() < low["is_feasible"].sum()
    torque_6000 = np.interp(6000, N0, values["Tem_av"][-1])
    assert np.nanmax(
        np.where(high["is_feasible"], high["Tem"], np.nan)
    ) == pytest.approx(torque_6000, rel=0.02)


def test_plots(case_values):
    """The maps of the torque-speed and dq planes, a loss by name; an unknown name."""
    case, values = case_values
    fig, ax = case.plot_map(values, is_show_fig=False)
    assert ax.get_xlabel() == "Speed [rpm]" and ax.get_ylabel() == "Torque [N.m]"
    assert ax.get_title() == "Efficiency map"
    _, ax = case.plot_map(
        values, "stator joule", is_show_fig=False, levels=[500, 1000, 2000]
    )
    assert ax.get_title() == "stator joule losses map"
    _, ax = case.plot_dq_map(values, "Tem", index=1, is_show_fig=False)
    assert ax.get_title() == "Torque at 6000 rpm"
    with pytest.raises(KeyError, match="no map 'joule'"):
        case.plot_map(values, "joule", is_show_fig=False)
    with pytest.raises(ValueError, match="give the speeds N0_dq"):
        case.plot_dq_map({"dq_maps": []}, is_show_fig=False)


@pytest.mark.femm
@pytest.mark.slow
def test_magnetic_losses():
    """A 3 x 3 table with its mesh solutions and losses (FEMM): the magnetic losses of each point of the map by name
    (MagLUTdq on the mesh solutions), in the total; in the dq plane, the losses of the table interpolated.
    """
    lut_case = UseCaseLUTdq(
        name="LUT_Prius_losses",
        machines=["Toyota_Prius"],
        Id_min=-200,
        Id_max=0,
        n_Id=3,
        Iq_min=0,
        Iq_max=200,
        n_Iq=3,
        Nt_tot=16,
        Na_tot=1024,
        Kmesh_fineness=0.5,
        nb_worker=cpu_count(),
        is_get_meshsolution=True,
        is_loss=True,
    )
    case = map_case(
        lut_dq=None,
        lut_case=lut_case,
        N0=np.array([1000.0, 5000.0]),
        load_rate=np.array([0.5, 1.0]),
        is_loss=True,
        N0_dq=np.array([5000.0]),
        n_dq=11,
    )
    values = case().values

    # Losses by name, the magnetic ones positive, in the total
    assert set(values["losses"]) == {
        "stator joule",
        "stator core",
        "stator proximity",
        "rotor core",
        "rotor magnets",
    }
    assert np.all(values["losses"]["stator core"] > 0)
    assert np.all(values["losses"]["rotor core"] > 0)  # The time steps of the table
    magnetic = sum(
        loss for name, loss in values["losses"].items() if name != "stator joule"
    )
    np.testing.assert_allclose(values["Pmag_losses"], magnetic)
    np.testing.assert_allclose(
        values["P_in"], values["P_out"] + values["Pj_losses"] + magnetic
    )
    # The core losses grow with the speed (full load)
    assert values["losses"]["stator core"][1, 1] > values["losses"]["stator core"][1, 0]

    # dq plane: the magnetic losses of the table by name
    dq_map = values["dq_maps"][0]
    assert dq_map["Pmag_dict"]["stator core"].shape == (11, 11)
    assert np.all(dq_map["Pmag_dict"]["stator core"] > 0)
    np.testing.assert_allclose(dq_map["Ploss"], dq_map["Pj"] + dq_map["Pmag"])
    case.plot_dq_map(values, "stator core", is_show_fig=False)
