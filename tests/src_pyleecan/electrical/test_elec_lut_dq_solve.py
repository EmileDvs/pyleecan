"""ElecLUTdq: operating points without currents solved in the look-up table.

comp_OP, solve: a linear machine with the 3 phases and 4 pole pairs of the Toyota Prius (exact values), and a table
computed with FEMM.
"""

import logging

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.electrical import EEC_PMSM, ElecLUTdq, Electrical
from pyleecan.electrical.elec_lut_dq import _search_grid
from pyleecan.errors import InputError
from pyleecan.loss import LossModelMagnet, LossModelSteinmetz
from pyleecan.magnetics import MagLUTdq
from pyleecan.output import LUTdq
from pyleecan.simulation import InputCurrent, OPdq, Simu1
from tests.src_pyleecan.magnetics.test_mag_lut import LUT  # noqa: F401 (fixture)
from tests.src_pyleecan.output.test_lut_dq import (
    ID,
    IQ,
    LD,
    LQ,
    PHIM,
    add_losses,
    linear_LUTdq,
)

N0 = 1000
"""Speed [rpm]"""
OMEGA = 2 * np.pi * N0 / 60
"""Mechanical speed [rad/s]"""


@pytest.fixture
def linear_lut():
    """Table of the linear machine."""
    Id, Iq = np.meshgrid(ID, IQ, indexing="ij")
    lut = linear_LUTdq(Id.ravel(), Iq.ravel())
    lut.simu.machine = load_machine("Toyota_Prius")
    return lut


def elec(lut, **kwargs):
    """Electrical model of the table: 0.05 Ohm, 100 Arms (the voltage not limiting by default)."""
    return ElecLUTdq(
        **{
            "eec": EEC_PMSM(R1=0.05),
            "LUT_enforced": lut,
            "Urms_max": 1e4,
            "Irms_max": 100,
            "n_interp": 40,
        }
        | kwargs
    )


def comp_OP(lut, OP=None, mag=None, **kwargs):
    """Operating point searched in the table at N0 (the largest torque by default)."""
    return elec(lut, **kwargs).comp_OP(
        OP or OPdq(N0=N0), machine=lut.simu.machine, mag=mag
    )


def mtpa_Id(current):
    """Id of the MTPA of the linear machine at a current magnitude (dT/dId = 0 on the circle)."""
    return (PHIM - np.sqrt(PHIM**2 + 8 * (LQ - LD) ** 2 * current**2)) / (4 * (LQ - LD))


def test_largest_torque(linear_lut):
    """Largest torque at 100 A (voltage not limiting), the one of the linear machine: Id = -50 A, Iq = 86.6 A."""
    point = comp_OP(linear_lut)
    Id, Iq = -50, np.sqrt(100**2 - 50**2)
    expected = 3 * 4 * ((PHIM + LD * Id) * Iq - LQ * Iq * Id)
    assert point["Tem_av"] == pytest.approx(expected, rel=1e-6)
    assert np.hypot(point["Id"], point["Iq"]) <= 100
    assert point["Phid"] == pytest.approx(PHIM + LD * point["Id"])
    assert point["Ud"] == pytest.approx(0.05 * point["Id"] - OMEGA * 4 * point["Phiq"])
    assert point["Pem_av"] == pytest.approx(point["Tem_av"] * OMEGA)
    # Joule losses only: P_in = Pem_av + Pj_losses
    assert point["P_in"] == pytest.approx(point["Pem_av"] + point["Pj_losses"])
    assert point["efficiency"] == pytest.approx(point["Pem_av"] / point["P_in"])


def test_voltage_limit(linear_lut):
    """A voltage limit lower than the voltage of the largest torque: a lower torque, the voltage kept."""
    free = comp_OP(linear_lut)
    U_free = np.hypot(free["Ud"], free["Uq"])
    point = comp_OP(linear_lut, Urms_max=0.8 * U_free)
    assert np.hypot(point["Ud"], point["Uq"]) <= 0.8 * U_free
    assert point["Tem_av"] < free["Tem_av"]


@pytest.mark.parametrize("interp_method", ["linear", "spline"])
def test_torque_asked(linear_lut, interp_method):
    """A torque asked at the lowest current, on the MTPA curve.

    The linear and spline interpolations of a linear machine give the same point, the objective "efficiency" too (Joule
    losses only).
    """
    full = comp_OP(linear_lut, interp_method=interp_method)
    OP = OPdq(N0=N0, Tem_av_ref=0.5 * full["Tem_av"])
    half = comp_OP(linear_lut, OP, interp_method=interp_method)
    assert half["Tem_av"] == pytest.approx(0.5 * full["Tem_av"], rel=1e-6)
    assert half["Id"] == pytest.approx(
        mtpa_Id(np.hypot(half["Id"], half["Iq"])), abs=1e-3
    )
    best = comp_OP(linear_lut, OP, interp_method=interp_method, objective="efficiency")
    assert best["Id"] == pytest.approx(half["Id"], abs=1e-3)
    assert best["Iq"] == pytest.approx(half["Iq"], abs=1e-3)


def test_no_torque(linear_lut):
    """No torque: the d-axis current only above the voltage limit.

    No current below the voltage limit; above it, the d-axis current which keeps the voltage (field weakening), still no
    torque.
    """
    point = comp_OP(linear_lut, OPdq(N0=N0, Tem_av_ref=0))
    assert np.hypot(point["Id"], point["Iq"]) == pytest.approx(0, abs=1e-6)
    Urms_max = 0.8 * OMEGA * 4 * PHIM  # Below the back-EMF
    point = comp_OP(linear_lut, OPdq(N0=N0, Tem_av_ref=0), Urms_max=Urms_max)
    assert point["Tem_av"] == pytest.approx(0, abs=1e-6)
    assert np.hypot(point["Ud"], point["Uq"]) <= Urms_max
    assert point["Iq"] == pytest.approx(0, abs=1e-6)
    assert point["Id"] < 0


def test_beyond_reach(linear_lut, caplog):
    """More torque than the largest one within the limits: the largest one, with a warning."""
    full = comp_OP(linear_lut)
    with caplog.at_level(logging.WARNING):
        point = comp_OP(linear_lut, OPdq(N0=N0, Tem_av_ref=2 * full["Tem_av"]))
    assert point["Tem_av"] == pytest.approx(full["Tem_av"])
    assert "cannot be reached within the limits" in caplog.text


def test_power_asked(linear_lut, caplog):
    """An output power: the torque of this power at the speed, limited by a torque given too; an input power."""
    point = comp_OP(linear_lut, OPdq(N0=N0, Pem_av_ref=5000))
    assert point["Pem_av"] == pytest.approx(5000, rel=1e-6)
    with caplog.at_level(logging.WARNING):
        point = comp_OP(linear_lut, OPdq(N0=N0, Pem_av_ref=5000, Tem_av_ref=20))
    assert point["Tem_av"] == pytest.approx(20, rel=1e-6)
    assert "above the torque limit" in caplog.text
    point = comp_OP(linear_lut, OPdq(N0=N0, Pem_av_in=5000))
    assert point["P_in"] == pytest.approx(5000, rel=1e-6)
    assert point["Pem_av"] < 5000  # The Joule losses
    with pytest.raises(InputError, match="needs a speed"):
        comp_OP(linear_lut, OPdq(N0=0, Pem_av_ref=5000))


def test_magnetic_losses(linear_lut, caplog):
    """The losses of the table in the search.

    The objective "efficiency" trades Joule and magnetic losses (the magnetic ones growing mostly with Iq here: more
    field weakening), the losses the table does not have are not counted (a warning).
    """
    add_losses(linear_lut)
    mag = MagLUTdq(
        loss_dict={
            "stator core": LossModelSteinmetz(group="stator core"),
            "rotor magnets": LossModelMagnet(group="rotor magnets"),
        }
    )
    full = comp_OP(linear_lut)
    OP = OPdq(N0=N0, Tem_av_ref=0.5 * full["Tem_av"])
    mtpa = comp_OP(linear_lut, OP, mag=mag)
    best = comp_OP(linear_lut, OP, mag=mag, objective="efficiency")
    assert best["Tem_av"] == pytest.approx(mtpa["Tem_av"], rel=1e-6)
    assert best["Iq"] < mtpa["Iq"] and best["Id"] < mtpa["Id"]
    assert (
        best["Pj_losses"] + best["Pmag_losses"]
        < mtpa["Pj_losses"] + mtpa["Pmag_losses"]
    )
    assert set(best["Pmag_losses_dict"]) == {"stator core", "rotor magnets"}
    assert best["P_in"] == pytest.approx(
        best["Pem_av"] + best["Pj_losses"] + best["Pmag_losses"]
    )
    mag.loss_dict["rotor core"] = LossModelSteinmetz(group="rotor core")
    with caplog.at_level(logging.WARNING):
        point = comp_OP(linear_lut, OP, mag=mag)
    assert "rotor core are not in the look-up table" in caplog.text
    assert point["Pmag_losses"] == pytest.approx(mtpa["Pmag_losses"])


@pytest.fixture
def generator_lut():
    """Table of the linear machine with negative q-axis currents (generator)."""
    Id, Iq = np.meshgrid(ID, [-200.0, -100.0, *IQ], indexing="ij")
    lut = linear_LUTdq(Id.ravel(), Iq.ravel())
    lut.simu.machine = load_machine("Toyota_Prius")
    return lut


def test_generator(generator_lut, linear_lut, caplog):
    """A negative torque or power (generator).

    The motor point mirrored (Iq opposite: the torque opposite, the Joule losses the same), the efficiency the
    electrical power given over the mechanical one taken; the largest negative torque; a table without negative q-axis
    currents: an error.
    """
    motor = comp_OP(generator_lut, OPdq(N0=N0, Tem_av_ref=50))
    point = comp_OP(generator_lut, OPdq(N0=N0, Tem_av_ref=-50))
    assert point["Tem_av"] == pytest.approx(-50, rel=1e-6)
    assert point["Id"] == pytest.approx(motor["Id"], abs=1e-3)
    assert point["Iq"] == pytest.approx(-motor["Iq"], abs=1e-3)
    assert point["Pj_losses"] == pytest.approx(motor["Pj_losses"], rel=1e-4)
    assert point["P_in"] == pytest.approx(point["Pem_av"] + point["Pj_losses"])
    assert point["efficiency"] == pytest.approx(point["P_in"] / point["Pem_av"])
    assert 0 < point["efficiency"] < 1
    # Output and input powers asked
    point = comp_OP(generator_lut, OPdq(N0=N0, Pem_av_ref=-5000))
    assert point["Pem_av"] == pytest.approx(-5000, rel=1e-6)
    point = comp_OP(generator_lut, OPdq(N0=N0, Pem_av_in=-5000))
    assert point["P_in"] == pytest.approx(-5000, rel=1e-6)
    # Largest negative torque: the largest motor torque mirrored
    full = comp_OP(generator_lut)
    with caplog.at_level(logging.WARNING):
        point = comp_OP(generator_lut, OPdq(N0=N0, Tem_av_ref=-1e4))
    assert point["Tem_av"] == pytest.approx(-full["Tem_av"], rel=1e-6)
    assert "cannot be reached within the limits" in caplog.text
    # A table without negative q-axis currents
    with pytest.raises(InputError, match="negative q-axis currents"):
        comp_OP(linear_lut, OPdq(N0=N0, Tem_av_ref=-50))


def test_torque_ripple_limit(linear_lut, caplog):
    """A limit of the peak-to-peak torque ripple (0.1 Iq N.m in the linear table, interpolated).

    The largest torque at the ripple limit (Iq = 50 A), below the one of the current limit; the points of the dq maps
    beyond it not feasible; more torque asked than the ripple allows: the largest one, with a warning; a table without
    ripple: an error.
    """
    free = comp_OP(linear_lut)
    assert free["Tem_rip_pp"] == pytest.approx(0.1 * free["Iq"])
    point = comp_OP(linear_lut, Tem_rip_max=5)
    assert point["Tem_rip_pp"] == pytest.approx(5, rel=1e-6)
    assert point["Iq"] == pytest.approx(50, rel=1e-6)
    assert point["Tem_av"] < free["Tem_av"]
    # A torque the ripple allows: the MTPA point; more: the largest one at the ripple limit
    OP = OPdq(N0=N0, Tem_av_ref=0.5 * point["Tem_av"])
    limited, mtpa = comp_OP(linear_lut, OP, Tem_rip_max=5), comp_OP(linear_lut, OP)
    assert (limited["Id"], limited["Iq"]) == pytest.approx((mtpa["Id"], mtpa["Iq"]))
    with caplog.at_level(logging.WARNING):
        beyond = comp_OP(
            linear_lut, OPdq(N0=N0, Tem_av_ref=free["Tem_av"]), Tem_rip_max=5
        )
    assert beyond["Tem_av"] == pytest.approx(point["Tem_av"], rel=1e-6)
    assert "cannot be reached within the limits" in caplog.text
    # Maps in the dq plane
    Id, Iq = np.meshgrid([-50.0, 0.0], [40.0, 60.0], indexing="ij")
    values = elec(linear_lut, Tem_rip_max=5).comp_dq_values(
        Id, Iq, N0=N0, machine=linear_lut.simu.machine
    )
    np.testing.assert_allclose(values["Tem_rip_pp"], 0.1 * Iq)
    assert values["is_feasible"].tolist() == [[True, False], [True, False]]
    # A table without torque ripple
    linear_lut.Tem_rip_pp = None
    with pytest.raises(InputError, match="no torque ripple"):
        comp_OP(linear_lut, Tem_rip_max=5)
    assert np.isnan(comp_OP(linear_lut)["Tem_rip_pp"])


def simulation(lut, OP, elec_model):
    """Simulation of the electrical model at an operating point."""
    simu = Simu1(name="elec_lut_solve", machine=lut.simu.machine)
    simu.input = InputCurrent(OP=OP, Nt_tot=8, Na_tot=64)
    simu.elec = elec_model
    return simu


def test_run_solves(linear_lut):
    """An operating point without currents solved by run, then the equivalent circuit at its currents.

    The voltages and torque of the search.
    """
    model = elec(linear_lut, eec=EEC_PMSM(R1=0.05, type_skin_effect=0))
    full = comp_OP(linear_lut)
    OP = OPdq(N0=N0, Tem_av_ref=0.5 * full["Tem_av"])
    point = model.comp_OP(OP, machine=linear_lut.simu.machine)
    output = simulation(linear_lut, OP, model).run()
    out_OP = output.elec.OP
    assert out_OP.get_Id_Iq() == pytest.approx({"Id": point["Id"], "Iq": point["Iq"]})
    assert out_OP.get_Ud_Uq() == pytest.approx({"Ud": point["Ud"], "Uq": point["Uq"]})
    assert output.elec.Tem_av == pytest.approx(point["Tem_av"])
    assert OP.Id_ref is None  # The operating point of the input unchanged
    # A model which does not solve the operating point: its currents are needed
    with pytest.raises(InputError, match="OP.Iq_ref missing"):
        simulation(linear_lut, OP, Electrical(eec=EEC_PMSM(R1=0.05))).run()


@pytest.mark.femm
def test_check_of_losses(LUT, caplog):  # noqa: F811 (fixture)
    """Objective "efficiency" with the magnetic losses on the mesh solution.

    The losses of the search (interpolated in the losses of the table) checked by simulations at the points found. The
    losses on the interpolated mesh solution are lower than the interpolated losses (40 % for the stator core):
    corrected, a point of lower losses (3 simulations).
    """
    loss_dict = {
        "stator core": LossModelSteinmetz(group="stator core"),
        "rotor magnets": LossModelMagnet(group="rotor magnets"),
    }
    mag = MagLUTdq(
        LUT_enforced=LUT,
        is_periodicity_a=True,
        is_periodicity_t=True,
        loss_dict=loss_dict,
    )
    model = ElecLUTdq(LUT_enforced=LUT, Irms_max=150, objective="efficiency")
    simu = simulation(LUT, OPdq(N0=2000, Tem_av_ref=150), model)
    simu.input.Nt_tot, simu.input.Na_tot = 16, 1024
    simu.mag = mag
    with caplog.at_level(logging.INFO):
        output = simu.run()
    assert "(check of the operating point)" in caplog.text
    assert "Magnetic losses of the table corrected by" in caplog.text
    assert output.mag.Tem_av == pytest.approx(150, rel=0.05)
    assert "corrected by 3 simulation(s)" in caplog.text
    # The point searched with the losses of the table, not corrected
    point = model.comp_OP(
        OPdq(N0=2000, Tem_av_ref=150), machine=LUT.simu.machine, mag=mag
    )
    estimate = point["Pmag_losses_dict"]["stator core"]
    assert output.loss.loss_dict["stator core"].scalar_value < 0.7 * estimate
    assert output.elec.OP.get_Id_Iq()["Id"] > point["Id"]  # Less field weakening


def test_search_grid():
    """Bounds of the currents of the table, n_interp shared in proportion to its currents."""
    lut = LUTdq(Id=np.linspace(-200, 0, 5), Iq=np.linspace(0, 300, 15))
    assert _search_grid(lut, 100) == (-200, 0, 0, 300, 25, 75)
    # A single current along an axis: kept
    lut = LUTdq(Id=np.zeros(1), Iq=np.linspace(0, 300, 15))
    assert _search_grid(lut, 100)[4:] == (1, 93)
