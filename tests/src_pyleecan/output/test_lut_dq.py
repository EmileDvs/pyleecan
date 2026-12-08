"""LUTdq: grid of the table, inductances, interpolation, files (a linear machine: exact values)."""

import gc

import numpy as np
import pytest

from pyleecan import load, load_machine
from pyleecan.electrical import EEC_PMSM, Electrical
from pyleecan.output import LUTdq, OutLossModel, Output, lut_dq
from pyleecan.simulation import DataKeeper, Simu1, VarLoadCurrent

LD, LQ, PHIM = 1e-3, 2e-3, 0.1
"""Inductances [H] and magnet flux linkage [Wb] of the linear machine"""
ID = np.array([-100.0, -50.0, 0.0, 50.0])
IQ = np.array([0.0, 100.0, 200.0])
"""Currents of the grid [Arms]"""


def linear_LUTdq(Id, Iq):
    """LUTdq of a linear machine at the operating points (Id, Iq), in the order given.

    The flux linkages and torques of its simulations (without their outputs).
    """
    simu = Simu1(elec=Electrical(eec=EEC_PMSM(Phid_mag=PHIM, Phiq_mag=0)))
    simu.var_simu = VarLoadCurrent()
    OP = np.column_stack([np.full(Id.size, 1000.0), Id, Iq])
    simu.var_simu.set_OP_array(OP, "N0", "Id", "Iq", simu=simu)
    phid, phiq = PHIM + LD * Id, LQ * Iq
    LUT = LUTdq(simu=simu, Phi_dqh_mean=np.column_stack([phid, phiq, 0 * Id]))
    LUT.xoutput_dict = {
        "Tem_av": DataKeeper(symbol="Tem_av", result=list(phid * Iq - phiq * Id)),
        "Tem_rip_pp": DataKeeper(symbol="Tem_rip_pp", result=list(0.1 * Iq)),
    }
    return LUT


@pytest.fixture
def LUT():
    Id, Iq = np.meshgrid(ID, IQ, indexing="ij")
    # Not in the order of the grid
    order = np.random.default_rng(0).permutation(Id.size)
    LUT = linear_LUTdq(Id.ravel()[order], Iq.ravel()[order])
    LUT.comp_grid()
    return LUT


def test_comp_grid(LUT):
    """Currents sorted, values on the grid, inductances of the linear machine (zero currents included)."""
    Id, Iq = np.meshgrid(ID, IQ, indexing="ij")
    assert np.array_equal(LUT.Id, ID) and np.array_equal(LUT.Iq, IQ)
    assert LUT.phidm == pytest.approx(PHIM)
    np.testing.assert_allclose(LUT.phid, PHIM + LD * Id)
    np.testing.assert_allclose(LUT.phiq, LQ * Iq)
    np.testing.assert_allclose(LUT.Tem_av, LUT.phid * Iq - LUT.phiq * Id)
    np.testing.assert_allclose(LUT.Tem_rip_pp, 0.1 * Iq)
    for name, L in [("Lds", LD), ("Ldi", LD), ("Lqs", LQ), ("Lqi", LQ)]:
        np.testing.assert_allclose(getattr(LUT, name), L, err_msg=name)


def test_secant_at_zero_current():
    """At a zero current, the secant inductance is the mean of the neighbouring ones (one at an end)."""
    Id, Iq = np.meshgrid([-100.0, 0.0, 100.0], [0.0, 100.0], indexing="ij")
    LUT = linear_LUTdq(Id.ravel(), Iq.ravel())
    # Saturation along d
    LUT.Phi_dqh_mean[:, 0] = PHIM + LD * Id.ravel() + 1e-7 * Id.ravel() ** 2
    LUT.comp_grid()
    np.testing.assert_allclose(LUT.Lds[:, 0], [LD - 1e-5, LD, LD + 1e-5])
    np.testing.assert_allclose(LUT.Lqs[:, 0], LQ)  # Iq = 0 at the end: the next value


def test_single_current():
    """A single d-axis current: interpolation along q, at that current only."""
    LUT = linear_LUTdq(np.zeros(3), IQ)
    assert LUT.interp("phiq", 0, 150) == pytest.approx(150 * LQ)
    assert np.isnan(LUT.interp("phiq", -10, 150))
    np.testing.assert_allclose(LUT.Lqi, LQ)
    assert np.all(np.isnan(LUT.Lds))  # No d-axis current: no d-axis inductance


def test_not_a_grid():
    """Operating points which are not a rectangular grid (a cross, a point twice and one missing)."""
    with pytest.raises(ValueError, match="not a grid"):
        linear_LUTdq(np.array([0.0, -50, 0]), np.array([0.0, 0, 100])).comp_grid()
    with pytest.raises(ValueError, match=r"each \(Id, Iq\) once"):
        linear_LUTdq(
            np.array([0.0, 0, -50, -50]), np.array([0.0, 0, 0, 100])
        ).comp_grid()


def test_no_torque():
    """A table without the torque of its simulations: no torque on its grid."""
    LUT = linear_LUTdq(np.array([0.0, 0, -100, -100]), np.array([0.0, 100, 0, 100]))
    LUT.xoutput_dict = {}
    assert LUT.interp("phid", -50, 50) == pytest.approx(PHIM - 50 * LD)
    with pytest.raises(ValueError, match="no Tem_av values"):
        LUT.interp("Tem_av", 0, 0)


def test_interp(LUT):
    assert LUT.interp("phid", -75, 150) == pytest.approx(PHIM - 75 * LD)
    values = LUT.interp("phiq", np.array([0.0, 10.0]), np.array([50.0, 150.0]))
    np.testing.assert_allclose(values, LQ * np.array([50.0, 150.0]))
    assert np.isnan(LUT.interp("Lds", -200, 0))  # Out of the grid
    with pytest.raises(ValueError, match="not a quantity of the grid"):
        LUT.interp("Phid", 0, 0)


def test_interp_spline(LUT):
    """Spline interpolation of the table.

    Spline interpolation: exact on the bilinear torque of the linear machine, NaN out of the grid; one interpolant for
    many evaluations, of the shape of the currents.
    """
    Id, Iq = -75.0, 150.0
    Tem = (PHIM + LD * Id) * Iq - LQ * Iq * Id
    assert LUT.interp("Tem_av", Id, Iq, method="spline") == pytest.approx(Tem)
    interpolant = LUT.get_interpolant("phid", "spline")
    values = interpolant(np.array([[-75.0, -200.0]]), np.array([[150.0, 0.0]]))
    assert values.shape == (1, 2)
    assert values[0, 0] == pytest.approx(PHIM - 75 * LD) and np.isnan(values[0, 1])
    with pytest.raises(ValueError, match="'linear' or 'spline', not 'cubic'"):
        LUT.get_interpolant("phid", "cubic")
    with pytest.raises(ValueError, match="at least two currents"):
        linear_LUTdq(np.zeros(3), IQ).get_interpolant("phiq", "spline")


def add_losses(LUT, *, names=("stator core", "rotor magnets")):
    """Outputs of the simulations of the table with losses linear in the currents.

    2 W/Hz per ampere of Id, and 1 W/Hz^2 per ampere of Iq, by loss name (each name doubled after the first).
    """
    OP = LUT.get_OP_array("Id", "Iq")
    LUT.output_list = []
    for Id, Iq in OP:
        output = Output()
        for k, name in enumerate(names):
            output.loss.loss_dict[name] = OutLossModel(
                name=name, coeff_dict={"1": 2**k * 2 * abs(Id), "2": 2**k * Iq}
            )
        LUT.output_list.append(output)


def test_loss_interpolant(LUT_Prius):
    """Losses of the simulations of the table at a speed, interpolated on the grid: exact for linear losses."""
    add_losses(LUT_Prius)
    assert LUT_Prius.get_loss_names() == ["stator core", "rotor magnets"]
    felec = 1500 / 60 * 4
    losses = LUT_Prius.get_loss_interpolant(["rotor magnets", "stator core"], N0=1500)
    values = losses(np.array([-75.0, -200.0]), np.array([150.0, 0.0]))
    core = 2 * 75 * felec + 150 * felec**2
    np.testing.assert_allclose(values[0], [2 * core, core])
    assert np.all(np.isnan(values[1]))  # Out of the grid
    with pytest.raises(ValueError, match="rotor core are not computed"):
        LUT_Prius.get_loss_interpolant(["rotor core"], N0=1500)
    # A loss missing in one simulation: not a loss of the table
    del LUT_Prius.output_list[3].loss.loss_dict["rotor magnets"]
    assert LUT_Prius.get_loss_names() == ["stator core"]
    assert LUTdq().get_loss_names() == []


def test_cache(LUT_Prius, monkeypatch):
    """Interpolants and loss coefficients computed once by table.

    Again when the grid or the outputs are replaced; the losses at another speed from the same coefficients; the cache
    removed with the table.
    """
    interpolant = LUT_Prius.get_interpolant("phid")
    assert LUT_Prius.get_interpolant("phid") is interpolant
    assert LUT_Prius.get_interpolant("phid", "spline") is not interpolant
    LUT_Prius.phid = LUT_Prius.phid + 0.1  # Replaced: built again
    assert LUT_Prius.get_interpolant("phid")(-75, 150) == pytest.approx(
        interpolant(-75, 150) + 0.1
    )
    # Loss coefficients read once from the outputs, the speed applied to them
    add_losses(LUT_Prius)
    calls = []
    read = LUTdq._get_loss_coefficients
    monkeypatch.setattr(
        LUTdq,
        "_get_loss_coefficients",
        lambda self, names: calls.append(1) or read(self, names),
    )
    for N0 in (1500, 3000):
        felec = N0 / 60 * 4
        core = 2 * 75 * felec + 150 * felec**2
        values = LUT_Prius.get_loss_interpolant(["stator core"], N0=N0)(
            np.array([-75.0]), np.array([150.0])
        )
        np.testing.assert_allclose(values, [[core]])
    assert len(calls) == 1
    add_losses(LUT_Prius)  # New outputs: read again
    LUT_Prius.get_loss_interpolant(["stator core"], N0=1500)
    assert len(calls) == 2
    # Removed with the table
    table = linear_LUTdq(np.zeros(3), IQ)
    table.get_interpolant("phiq")
    key = id(table)
    assert key in lut_dq._CACHES
    del table
    gc.collect()
    assert key not in lut_dq._CACHES


def test_interp_computes_grid():
    """The grid is computed from the simulations of the table when it is first needed."""
    LUT = linear_LUTdq(np.array([0.0, 0, -100, -100]), np.array([0.0, 100, 0, 100]))
    assert LUT.Id is None
    # Torque of the linear machine: bilinear, exact on the grid
    assert LUT.interp("Tem_av", -50, 50) == pytest.approx(
        (PHIM - 50 * LD) * 50 + 50 * LQ * 50
    )
    assert np.array_equal(LUT.Id, [-100, 0])


def test_get_grid(LUT):
    """The table reduced to its grid: the simulation and the grid, without the outputs."""
    grid = LUT.get_grid()
    assert grid.output_list == [] and grid.xoutput_dict == {}
    np.testing.assert_allclose(grid.Ldi, LUT.Ldi)
    assert grid.simu.var_simu is not None  # The simulation which computed the table
    assert grid.interp("phid", -75, 150) == pytest.approx(PHIM - 75 * LD)


def test_get_grid_values(LUT):
    """Values of the operating points on the grid, as the quantities of the grid."""
    values_OP = np.array(LUT.xoutput_dict["Tem_av"].result)
    np.testing.assert_allclose(LUT.get_grid_values(values_OP), LUT.Tem_av)


def test_save_load(LUT, tmp_path):
    grid = LUT.get_grid()
    grid.save(tmp_path / "grid.json")
    assert load(tmp_path / "grid.json") == grid


def test_interp_empty_table():
    """A table without grid nor simulation says what to do."""
    with pytest.raises(ValueError, match="run its simulation first"):
        LUTdq().interp("Tem_av", 0, 0)


@pytest.fixture
def LUT_Prius(LUT):
    """The table of the linear machine with the 3 phases and 4 pole pairs of the Toyota Prius."""
    LUT.simu.machine = load_machine("Toyota_Prius")
    return LUT
