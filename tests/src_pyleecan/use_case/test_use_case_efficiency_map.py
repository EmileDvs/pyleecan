"""UseCaseEfficiencyMap.

The maps of the Toyota Prius (400 Vrms, 200 Arms) on its table stored in tests/data/lut (without FEMM, the Joule losses
only), and with the magnetic losses of a small table computed with FEMM.
"""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan.loss import LossModelBertotti
from pyleecan.use_case import UseCase, UseCaseEfficiencyMap, UseCaseLUTdq, UseCaseMTPA
from tests.data.lut import prius_lut

N0 = np.array([500.0, 2000, 4000, 6000])
"""Speeds of the map [rpm]"""
LOAD_RATE = np.array([0.25, 0.5, 1.0])
"""Load rates of the map"""


def mtpa_case(**kwargs):
    """MTPA of the Toyota Prius on the stored table at 4 speeds and 3 load rates."""
    return UseCaseMTPA(
        **{
            "name": "MTPA_Prius",
            "lut_dq": prius_lut(),
            "N0": N0,
            "load_rate": LOAD_RATE,
            "Urms_max": 400,
            "Irms_max": 200,
            "interp_method": "spline",
            "type_loss": "joule",  # The stored table has no mesh solutions
        }
        | kwargs
    )


def map_case(**kwargs):
    """Map of the Toyota Prius on the points of its MTPA, a map of the dq plane at 1000 and 6000 rpm."""
    return UseCaseEfficiencyMap(
        **{
            "name": "Map_Prius",
            "mtpa_case": mtpa_case(),
            "type_loss": "joule",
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
    _case, values = case_values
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
    _fig, ax = case.plot_map(values, is_show_fig=False)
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


def test_user_points(case_values):
    """The points of the user on the table.

    The torques of the MTPA asked give its currents; these currents give its values; the same torques at every speed (by
    load).
    """
    _, values = case_values
    common = {"name": "Map_user", "lut_dq": prius_lut(), "N0": N0, "type_loss": "joule"}
    common |= {"Urms_max": 400, "Irms_max": 200, "interp_method": "spline"}

    # Torques asked by load and speed: the currents of the MTPA
    by_torque = UseCaseEfficiencyMap(**common, Tem_av_ref=values["Tem_av"])().values
    np.testing.assert_allclose(by_torque["Tem_av"], values["Tem_av"], rtol=1e-3)
    np.testing.assert_allclose(by_torque["I0"], values["I0"], rtol=2e-3, atol=0.5)

    # Currents by load and speed: the values of the MTPA
    by_current = UseCaseEfficiencyMap(
        **common, Id=values["Id"], Iq=values["Iq"]
    )().values
    for name in ("Tem_av", "efficiency", "P_loss"):
        np.testing.assert_allclose(
            by_current[name], values[name], rtol=1e-6, err_msg=name
        )

    # Torques by load, the same at every speed
    by_load = UseCaseEfficiencyMap(**common, Tem_av_ref=np.array([50.0, 100]))().values
    assert by_load["Tem_av"].shape == (2, N0.size)
    np.testing.assert_allclose(by_load["Tem_av"][:, 0], [50, 100], rtol=1e-3)
    np.testing.assert_allclose(by_load["N0"][1], N0)


def test_loss_options():
    """The options of the loss models of the MTPA and of the map given to their magnetic model."""
    options = {
        "type_loss_model_core": "Bertotti",
        "is_stacking_factor": False,
        "k_hy": 100.0,
    }
    simu = mtpa_case(type_loss="all", **options).get_simu()
    core = simu.mag.loss_dict["stator core"]
    assert isinstance(core, LossModelBertotti) and core.k_hy == 100
    assert not core.is_stacking_factor
    case = UseCaseEfficiencyMap(
        name="Map", lut_dq=prius_lut(), N0=N0, Tem_av_ref=np.array([50.0])
    )
    core = case.model_copy(update=options).get_simu().mag.loss_dict["rotor core"]
    assert isinstance(core, LossModelBertotti) and core.k_hy == 100


def test_mtpa_reused(case_values, monkeypatch):
    """The outputs of the MTPA are the ones of the map when they have the losses asked.

    The Joule losses only; with the stator core losses, the map simulates the currents of the MTPA again.
    """
    _, _values = case_values
    mtpa_output = mtpa_case()(fidelity="fast").output
    case = map_case(mtpa_case=mtpa_output)
    assert case.run_simu() is mtpa_output

    # The stator core losses asked: a simulation of the map (its simulation not run here)
    monkeypatch.setattr(UseCase, "run_simu", lambda self: "simulated")
    case.type_loss = "joule+stator core"
    assert case.run_simu() == "simulated"


def test_points_errors():
    """The points given in one form: an MTPA not run, both forms, neither, a shape not of the speeds."""
    with pytest.raises(TypeError, match="computed by calling the use case"):
        map_case().get_simu()
    with pytest.raises(ValueError, match=r"not both \(N0, lut_dq given\)"):
        map_case(
            mtpa_case=mtpa_case()(fidelity="fast").output, N0=N0, lut_dq=prius_lut()
        ).get_simu()
    with pytest.raises(
        ValueError, match="give the operating points: mtpa_case, or the speeds"
    ):
        UseCaseEfficiencyMap(name="Map", lut_dq=prius_lut()).get_simu()
    with pytest.raises(
        ValueError, match="by their torques Tem_av_ref, or by their currents"
    ):
        UseCaseEfficiencyMap(
            name="Map", lut_dq=prius_lut(), N0=N0, Id=np.zeros(2)
        ).get_simu()
    with pytest.raises(ValueError, match=r"not with the shape \(2, 3\)"):
        UseCaseEfficiencyMap(
            name="Map", lut_dq=prius_lut(), N0=N0, Tem_av_ref=np.ones((2, 3))
        ).get_simu()


@pytest.mark.femm
@pytest.mark.slow
def test_magnetic_losses():
    """A 3 x 3 table with its mesh solutions and losses (FEMM).

    The magnetic losses of each point of the map by name (MagLUTdq on the mesh solutions), in the total; in the dq
    plane, the losses of the table interpolated.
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
    # MTPA without the losses: the map simulates its currents again with the magnetic losses
    case = map_case(
        mtpa_case=mtpa_case(
            lut_dq=None,
            lut_case=lut_case,
            N0=np.array([1000.0, 5000.0]),
            load_rate=np.array([0.5, 1.0]),
            type_loss="joule",
        ),
        type_loss="all",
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
