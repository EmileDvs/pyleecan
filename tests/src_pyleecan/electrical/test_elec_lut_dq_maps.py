"""ElecLUTdq.comp_dq_values.

The quantities of the table on a grid of dq currents at a speed (the maps of the dq plane), on the linear machine of the
Toyota Prius (3 phases, 4 pole pairs, exact values).
"""

import numpy as np
import pytest

from pyleecan.loss import LossModelMagnet, LossModelSteinmetz
from pyleecan.magnetics import MagLUTdq
from pyleecan.simulation import OPdq
from tests.src_pyleecan.electrical.test_elec_lut_dq_solve import (  # noqa: F401 (fixture)
    N0,
    OMEGA,
    elec,
    linear_lut,
)
from tests.src_pyleecan.output.test_lut_dq import LD, LQ, PHIM, add_losses


def grid():
    """Currents of a map: 5 x 4 over the table (Id from -100 to 50 A, Iq from 0 to 200 A), one point out of it."""
    Id, Iq = np.meshgrid(np.linspace(-100, 50, 5), np.linspace(0, 200, 4))
    Id[0, 0] = -150  # Out of the grid of the table
    return Id, Iq


def test_values(linear_lut):  # noqa: F811 (fixture)
    """The quantities of the linear machine on the grid, of its shape; NaN out of the table; the limits."""
    Id, Iq = grid()
    values = elec(linear_lut, Urms_max=60).comp_dq_values(
        Id, Iq, N0=N0, machine=linear_lut.simu.machine
    )
    assert values["Tem"].shape == Id.shape

    # Flux linkages, voltages, torque, losses of the linear machine (R = 0.05 Ohm)
    inside = np.ones(Id.shape, dtype=bool)
    inside[0, 0] = False
    Phid, Phiq = PHIM + LD * Id, LQ * Iq
    Ud, Uq = 0.05 * Id - 4 * OMEGA * Phiq, 0.05 * Iq + 4 * OMEGA * Phid
    Tem = 3 * 4 * (Phid * Iq - Phiq * Id)
    Pj = 3 * 0.05 * (Id**2 + Iq**2)
    expected = {"Phid": Phid, "Phiq": Phiq, "Ud": Ud, "Uq": Uq, "Tem": Tem, "Pj": Pj}
    for name, value in expected.items():
        np.testing.assert_allclose(values[name][inside], value[inside], err_msg=name)
    np.testing.assert_allclose(values["Pem"][inside], (Tem * OMEGA)[inside])
    np.testing.assert_allclose(values["P_in"][inside], (Tem * OMEGA + Pj)[inside])
    assert values["Pmag_dict"] == {}  # No magnetic model

    # Out of the table: NaN, not feasible
    for name in ("Tem", "P_in", "efficiency"):
        assert np.isnan(values[name][0, 0]), name
    assert not values["is_feasible"][0, 0]

    # Feasible: within 60 Vrms and 100 Arms (the limits of elec)
    feasible = inside & (np.hypot(Ud, Uq) <= 60) & (np.hypot(Id, Iq) <= 100)
    np.testing.assert_array_equal(values["is_feasible"], feasible)

    # Efficiency: 0 without output power, else Pem / P_in
    motor = inside & (Tem > 0)
    np.testing.assert_allclose(
        values["efficiency"][motor], (Tem * OMEGA / (Tem * OMEGA + Pj))[motor]
    )


def test_operating_point(linear_lut):  # noqa: F811 (fixture)
    """At the point found by comp_OP, the same quantities."""
    model = elec(linear_lut)
    point = model.comp_OP(OPdq(N0=N0), machine=linear_lut.simu.machine)
    values = model.comp_dq_values(
        np.array(point["Id"]),
        np.array(point["Iq"]),
        N0=N0,
        machine=linear_lut.simu.machine,
    )
    assert values["Tem"] == pytest.approx(point["Tem_av"])
    assert values["P_in"] == pytest.approx(point["P_in"])
    assert values["efficiency"] == pytest.approx(point["efficiency"])


def test_magnetic_losses(linear_lut):  # noqa: F811 (fixture)
    """The magnetic losses of the magnetic model interpolated in the losses of the table, by name."""
    add_losses(linear_lut)
    mag = MagLUTdq(
        loss_dict={
            "stator core": LossModelSteinmetz(group="stator core"),
            "rotor magnets": LossModelMagnet(group="rotor magnets"),
        }
    )
    Id, Iq = np.array([-75.0, -50.0]), np.array([150.0, 100.0])
    values = elec(linear_lut).comp_dq_values(
        Id, Iq, N0=N0, machine=linear_lut.simu.machine, mag=mag
    )

    # Losses of add_losses: 2 W/Hz per A of Id and 1 W/Hz^2 per A of Iq (doubled for the second name)
    felec = N0 / 60 * 4
    core = 2 * np.abs(Id) * felec + Iq * felec**2
    np.testing.assert_allclose(values["Pmag_dict"]["stator core"], core)
    np.testing.assert_allclose(values["Pmag_dict"]["rotor magnets"], 2 * core)
    np.testing.assert_allclose(values["Pmag"], 3 * core)
    np.testing.assert_allclose(values["Ploss"], values["Pj"] + 3 * core)
