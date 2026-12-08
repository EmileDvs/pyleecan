"""UseCaseMTPA: its look-up table given as a use case, a file or the table itself (a linear machine, no FEMM)."""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.output import LUTdq
from pyleecan.use_case import UseCaseLUTdq, UseCaseMTPA
from tests.src_pyleecan.output.test_lut_dq import ID, IQ, linear_LUTdq


def linear_lut():
    """Table of the linear machine with the 3 phases and 4 pole pairs of the Toyota Prius."""
    i_d, i_q = np.meshgrid(ID, IQ, indexing="ij")
    lut = linear_LUTdq(i_d.ravel(), i_q.ravel())
    lut.simu.machine = load_machine("Toyota_Prius")
    return lut


class UseCaseLinearLUT(UseCaseLUTdq):
    """Table of the linear machine, without its simulations."""

    def run_simu(self):
        return self.convert_output(linear_lut())


def mtpa_case(**lut):
    """MTPA at 2 speeds and 2 load rates, the table given by lut (lut_case, lut_path or lut_dq)."""
    return UseCaseMTPA(
        name="MTPA",
        N0=np.array([1000.0, 3000.0]),
        load_rate=np.array([0.5, 1.0]),
        Urms_max=1e4,
        Irms_max=100,
        n_interp=20,
        type_loss="joule",  # The linear table has no mesh solutions
        **lut,
    )


def test_lut_forms(tmp_path):
    """The same MTPA from the use case of the table, its file and the table itself."""
    path = tmp_path / "lut.json"
    linear_lut().save(path)
    cases = {
        "lut_case": mtpa_case(lut_case=UseCaseLinearLUT(name="LUT")),
        "lut_path": mtpa_case(lut_path=str(path)),
        "lut_dq": mtpa_case(lut_dq=linear_lut()),
    }
    values = {name: case().values for name, case in cases.items()}
    expected = values["lut_dq"]
    assert expected["Tem_av"].shape == (2, 2)
    assert np.all(np.hypot(expected["Id"], expected["Iq"]) <= 100 + 1e-9)
    # Load rate 1: the maximum torque at 100 A of the linear machine (Id = -50 A)
    np.testing.assert_allclose(expected["Id"][1], -50, atol=10)
    for name in ("lut_case", "lut_path"):
        for key in ("Id", "Iq", "Tem_av"):
            np.testing.assert_allclose(values[name][key], expected[key], err_msg=name)
    # The definitions unchanged
    assert isinstance(cases["lut_case"].lut_case, UseCaseLUTdq)
    assert cases["lut_dq"].lut_dq is not None and cases["lut_dq"].lut_dq.Id is None


def test_one_lut():
    """Exactly one of lut_case, lut_path and lut_dq."""
    with pytest.raises(
        ValueError, match=r"one of lut_case, lut_path and lut_dq \(none given\)"
    ):
        mtpa_case().get_lut()
    case = mtpa_case(lut_path="lut.json", lut_dq=LUTdq())
    with pytest.raises(ValueError, match=r"\(lut_path, lut_dq given\)"):
        case.get_lut()
    with pytest.raises(TypeError, match="calling the use case"):
        mtpa_case(lut_case=UseCaseLinearLUT()).get_lut()


def test_loss_models():
    """The losses asked.

    The Joule losses only, without magnetic model; with the stator core losses or all the magnetic losses of the
    machine, the magnetic model of the table computes them at the time and angle steps of the table (its mesh solutions;
    8 time steps gave a fraction of the core losses).
    """
    case = mtpa_case(lut_dq=linear_lut())
    simu = case.get_simu()
    assert simu.mag is None
    assert (simu.input.Nt_tot, simu.input.Na_tot) == (
        8,
        64,
    )  # The electrical model only
    case.type_loss = "joule+stator core"
    assert list(case.get_simu().mag.loss_dict) == ["stator core"]
    case.type_loss = "all"
    simu = case.get_simu()
    assert (simu.input.Nt_tot, simu.input.Na_tot) == (
        2048,
        2048,
    )  # The ones of the table
    mag = simu.mag
    assert type(mag).__name__ == "MagLUTdq"
    assert mag.LUT_enforced is not None and mag.type_loss_interp == "mesh"
    assert list(mag.loss_dict) == [
        "stator core",
        "stator proximity",
        "rotor core",
        "rotor magnets",
    ]


def test_mtpa_options():
    """The interpolation and the objective given to the electrical model (ElecLUTdq).

    On a linear table without losses, the same points.
    """
    simu = mtpa_case(
        lut_dq=linear_lut(), interp_method="spline", objective="efficiency"
    ).get_simu()
    assert simu.elec.interp_method == "spline" and simu.elec.objective == "efficiency"
    assert simu.elec.Urms_max == 1e4 and simu.elec.Irms_max == 100
    linear = mtpa_case(lut_dq=linear_lut())().values
    spline = mtpa_case(
        lut_dq=linear_lut(), interp_method="spline", objective="efficiency"
    )().values
    for key in ("Id", "Iq", "Tem_av"):
        np.testing.assert_allclose(spline[key], linear[key], rtol=1e-4, atol=1e-3)


def test_torque_ripple_limit():
    """The torque ripple limit given to the electrical model.

    The largest torques at the ripple limit (0.1 Iq N.m in the linear table), below the ones without limit.
    """
    case = mtpa_case(lut_dq=linear_lut(), Tem_rip_max=5)
    assert case.get_simu().elec.Tem_rip_max == 5
    limited = case().values
    free = mtpa_case(lut_dq=linear_lut())().values
    np.testing.assert_allclose(limited["Iq"][1], 50, rtol=1e-4)  # Load rate 1
    assert np.all(limited["Tem_av"][1] < free["Tem_av"][1])
