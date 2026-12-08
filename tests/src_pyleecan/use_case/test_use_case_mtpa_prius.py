"""UseCaseMTPA of the Toyota Prius on its look-up table stored in tests/data/lut.

400 Vrms, 200 Arms; the table computed with FEMM, read without FEMM, checked against FEMM at the operating points of the
MTPA.
"""

import numpy as np
import pytest

from pyleecan.electrical import EEC_PMSM, ElecLUTdq
from pyleecan.output import LUTdq
from pyleecan.simulation import OPdq, VarLoadCurrent
from pyleecan.use_case import UseCaseLUTdq, UseCaseMTPA
from tests.data.lut import PRIUS_LUT_CASE, prius_lut

URMS_MAX = 400
"""Maximum RMS phase voltage [Vrms]"""
IRMS_MAX = 200
"""Maximum RMS phase current [Arms]"""
N0 = np.array([500.0, 2000, 4000, 6000, 8000])
"""Speeds [rpm]: below the base speed (500, 2000), at the voltage limit (4000), in flux weakening"""


def mtpa(**kwargs):
    """MTPA of the Toyota Prius on the stored table at 2 load rates (0.5, 1) and 5 speeds."""
    return UseCaseMTPA(
        name="MTPA_Prius",
        lut_dq=prius_lut(),
        N0=N0,
        load_rate=np.array([0.5, 1.0]),
        Urms_max=URMS_MAX,
        Irms_max=IRMS_MAX,
        type_loss="joule",  # The stored table is reduced to its grid: no losses
        **kwargs,
    )()


@pytest.fixture(scope="module")
def values():
    """Values of the MTPA, spline interpolation of the table."""
    return mtpa(interp_method="spline").values


def test_torque_speed(values):
    """The torque-speed curve: 395 N.m at 200 A below the base speed, then the voltage limit."""
    full, half = ({name: values[name][index] for name in values} for index in (1, 0))
    # Below the base speed: the current limit, the same point at 500 and 2000 rpm (FEMM 5.0)
    np.testing.assert_allclose(full["I0"][:3], IRMS_MAX, rtol=1e-6)
    assert np.all(full["U0"][:2] < URMS_MAX)
    assert full["Tem_av"][0] == pytest.approx(395.3, rel=2e-3)
    assert full["Tem_av"][1] == pytest.approx(full["Tem_av"][0], rel=1e-6)
    np.testing.assert_allclose(
        [full["Id"][0], full["Iq"][0]], [-154.2, 127.4], atol=1.0
    )

    # Above: the voltage limit, the torque decreasing (flux weakening), less than the current limit
    np.testing.assert_allclose(full["U0"][2:], URMS_MAX, rtol=1e-4)
    assert np.all(np.diff(full["Tem_av"]) <= 1e-6)
    assert np.all(full["I0"][3:] < IRMS_MAX)
    np.testing.assert_allclose(full["Tem_av"][2:], [393.2, 244.1, 168.5], rtol=5e-3)

    # Half load: half the torque at a lower current
    np.testing.assert_allclose(half["Tem_av"], 0.5 * full["Tem_av"], rtol=1e-4)
    assert np.all(half["I0"] < full["I0"])

    # Electrical power: the mechanical power and the Joule losses
    omega = 2 * np.pi * N0 / 60  # Mechanical speed [rad/s]
    np.testing.assert_allclose(
        full["Pem_av"], full["Tem_av"] * omega + full["Pj_losses"], rtol=1e-6
    )


def test_largest_torque_on_circle(values):
    """At 500 rpm (voltage not limiting) the full load is the largest torque on the circle of 200 A.

    The torque of the flux linkages of the table (qs p (phid Iq - phiq Id), the one of ElecLUTdq), within 0.1 % of the
    torque of the table (Maxwell stress tensor of the simulations).
    """
    lut = prius_lut()

    # Currents on the circle of the current limit (Id <= 0, Iq >= 0)
    angle = np.linspace(np.pi / 2, np.pi, 2001)
    i_d, i_q = IRMS_MAX * np.cos(angle), IRMS_MAX * np.sin(angle)

    # Torque of the flux linkages, and the one of the table
    phid, phiq = (
        lut.interp(name, i_d, i_q, method="spline") for name in ("phid", "phiq")
    )
    torque = 3 * 4 * (phid * i_q - phiq * i_d)
    torque_table = lut.interp("Tem_av", i_d, i_q, method="spline")

    assert values["Tem_av"][1, 0] == pytest.approx(np.nanmax(torque), rel=1e-5)
    assert np.nanmax(torque) == pytest.approx(np.nanmax(torque_table), rel=1e-3)


def test_linear(values):
    """Linear interpolation of the 9 x 9 table: within 1 % of the spline one."""
    linear = mtpa().values
    np.testing.assert_allclose(linear["Tem_av"], values["Tem_av"], rtol=1e-2)


def test_power():
    """An output power asked (30 kW) at 1200 and 5000 rpm.

    Reached within the limits, at a lower current than the largest torque.
    """
    lut = prius_lut()
    model = ElecLUTdq(
        eec=EEC_PMSM(),
        LUT_enforced=lut,
        Urms_max=URMS_MAX,
        Irms_max=IRMS_MAX,
        interp_method="spline",
    )
    for speed, i_d, i_q in ((1200, -76.0, 80.3), (5000, -12.1, 26.2)):
        point = model.comp_OP(OPdq(N0=speed, Pem_av_ref=3e4), machine=lut.simu.machine)
        assert point["Pem_av"] == pytest.approx(3e4, rel=1e-6)
        assert np.hypot(point["Ud"], point["Uq"]) <= URMS_MAX + 1e-6
        assert np.hypot(point["Id"], point["Iq"]) < IRMS_MAX
        np.testing.assert_allclose([point["Id"], point["Iq"]], [i_d, i_q], atol=0.5)


@pytest.mark.femm
def test_table_against_femm(values):
    """FEMM at the currents of the MTPA (both load rates, 5 speeds).

    Torque and flux linkages of the table within 1 % of the largest value with the spline interpolation, 3 % with the
    linear one.
    """
    i_d, i_q = values["Id"].ravel(), values["Iq"].ravel()

    # FEMM at the operating points (the settings of the table), with the open circuit (flux of the magnets)
    simu = PRIUS_LUT_CASE.get_simu()
    points = np.vstack(
        [[1000.0, 0, 0], np.column_stack([np.full(i_d.size, 1000.0), i_d, i_q])]
    )
    simu.var_simu = VarLoadCurrent(is_keep_all_output=True)
    simu.var_simu.set_OP_array(
        points, "N0", "Id", "Iq", is_update_input=True, input_index=0, simu=simu
    )
    femm = LUTdq(simu=simu)
    simu.run(output=femm)
    phi = femm.get_Phi_dqh_mean()[1:]
    femm_values = {
        "phid": phi[:, 0],
        "phiq": phi[:, 1],
        "Tem_av": np.array([out.mag.Tem_av for out in femm.output_list])[1:],
    }

    # Table interpolated at the same currents
    lut = prius_lut()
    for method, rtol in (("spline", 0.01), ("linear", 0.03)):
        for name, reference in femm_values.items():
            error = lut.interp(name, i_d, i_q, method=method) - reference
            assert np.abs(error).max() < rtol * np.abs(reference).max(), (method, name)


@pytest.mark.femm
@pytest.mark.slow
def test_stored_table():
    """The stored table is the one computed by its use case (PRIUS_LUT_CASE) with FEMM today."""
    case: UseCaseLUTdq = PRIUS_LUT_CASE
    grid = case().values["grid"]
    stored = prius_lut()
    np.testing.assert_allclose(grid.Id, stored.Id)
    np.testing.assert_allclose(grid.Iq, stored.Iq)
    for name in ("phid", "phiq", "Tem_av"):
        reference = getattr(stored, name)
        np.testing.assert_allclose(
            getattr(grid, name),
            reference,
            atol=1e-3 * np.abs(reference).max(),
            err_msg=name,
        )
