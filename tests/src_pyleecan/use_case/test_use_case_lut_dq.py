"""UseCaseLUTdq.

Look-up table of the Toyota Prius computed with FEMM, at the fidelity "fast" (2 x 2 grid); the simulation, the grid and
the comparisons without FEMM.
"""

import numpy as np
import pytest

from pyleecan import load, load_machine
from pyleecan.loss import LossModelBertotti, LossModelProximity, LossModelSteinmetz
from pyleecan.machine import Skew
from pyleecan.magnetics import MagElmer, MagFEMM
from pyleecan.output import LUTdq
from pyleecan.simulation import InputCurrent, VarLoadCurrent
from pyleecan.use_case import Reference, UseCaseLUTdq
from tests.src_pyleecan.output.test_lut_dq import ID, IQ, linear_LUTdq

USE_CASE = UseCaseLUTdq(
    name="Toyota_Prius_LUT",
    description="Flux linkages, inductances and torque of the Toyota Prius on a grid of dq currents",
    machines=["Toyota_Prius"],
    Id_min=-200,
    Id_max=0,
    n_Id=5,
    Iq_min=0,
    Iq_max=200,
    n_Iq=5,
    Nt_tot=120,
    Na_tot=2048,
    nb_worker=4,
    fast={
        "Id_min": -50,
        "n_Id": 2,
        "Iq_max": 100,
        "n_Iq": 2,
        "Nt_tot": 16,
        "Na_tot": 1024,
        "Kmesh_fineness": 0.5,
    },
    results={"N_simu": "simu.var_simu.nb_simu"},
    references=[
        Reference(
            name="grid.Tem_av.0.1",
            value=230.7,
            rtol=0.03,
            fidelity="fast",
            source="FEMM 5.0, Id = -50 A, Iq = 100 A (as test_mag_lut)",
        )
    ],
)
"""Look-up table: 5 x 5 grid at "full", 2 x 2 at "fast\""""


@pytest.mark.femm
def test_fast(tmp_path):
    """The table with the outputs of its simulations, its grid, saved and loaded."""
    case = USE_CASE.model_copy(update={"save_path": str(tmp_path / "LUT.json")})
    result = case(fidelity="fast")
    result.check()
    assert isinstance(result.output, LUTdq) and len(result.output.output_list) == 4
    grid = result.values["grid"]
    assert isinstance(grid, LUTdq) and grid.Tem_av.shape == (2, 2)
    assert grid.output_list == []  # Reduced to its grid
    assert result.values["N_simu"] == 4
    assert USE_CASE.n_Id == 5  # The definition unchanged
    lut = load(tmp_path / "LUT_fast.json")
    assert isinstance(lut, LUTdq)
    np.testing.assert_allclose(lut.Tem_av, grid.Tem_av)


def test_get_simu():
    """The simulation of the grid.

    InputCurrent, the magnetic model, VarLoadCurrent with every (Id, Iq) at N0, all the outputs kept.
    """
    simu = USE_CASE.get_simu()
    assert isinstance(simu.input, InputCurrent) and simu.input.Nt_tot == 120
    assert isinstance(simu.mag, MagFEMM) and simu.mag.nb_worker == 4
    assert simu.mag.is_periodicity_a and not simu.mag.is_get_meshsolution
    assert simu.mag.loss_dict == {}
    # The magnetic losses of each simulation
    simu = USE_CASE.model_copy(update={"is_loss": True}).get_simu()
    assert list(simu.mag.loss_dict) == [
        "stator core",
        "stator proximity",
        "rotor core",
        "rotor magnets",
    ]
    assert simu.loss is None and simu.elec is None
    # The options of the loss models given to them (default: Steinmetz, coefficients fitted, stacking factor)
    core = simu.mag.loss_dict["stator core"]
    assert isinstance(core, LossModelSteinmetz) and core.k_hy is None
    assert core.is_stacking_factor
    options = {"type_loss_model_core": "Bertotti", "is_stacking_factor": False}
    options |= {"k_hy": 100.0, "k_ed": 0.5, "k_ex": 0.0, "alpha_B": 2.0, "k_p": 1.0}
    use_case = USE_CASE.model_copy(update={"is_loss": True} | options)
    loss_dict = use_case.get_simu().mag.loss_dict
    core = loss_dict["rotor core"]
    assert isinstance(core, LossModelBertotti) and not core.is_stacking_factor
    assert (core.k_hy, core.k_ed, core.k_ex, core.alpha_B) == (100, 0.5, 0, 2)
    proximity = loss_dict["stator proximity"]
    assert isinstance(proximity, LossModelProximity) and proximity.k_p == 1
    assert isinstance(simu.var_simu, VarLoadCurrent)
    assert simu.var_simu.is_keep_all_output
    points = simu.var_simu.get_OP_array("N0", "Id", "Iq")
    assert points.shape == (25, 3) and np.all(points[:, 0] == 1000)
    assert set(points[:, 1]) == set(np.linspace(-200, 0, 5))
    assert set(points[:, 2]) == set(np.linspace(0, 200, 5))
    assert USE_CASE.get_variants() == []


def test_currents():
    """The currents of an axis: their values, or their bounds and number."""
    case = UseCaseLUTdq(Id=np.array([-10.0, 0]), Iq_min=0, Iq_max=10, n_Iq=3)
    i_d, i_q = case.get_currents()
    np.testing.assert_array_equal(i_d, [-10, 0])
    np.testing.assert_array_equal(i_q, [0, 5, 10])
    with pytest.raises(ValueError, match="give Id, or Id_min, Id_max and n_Id"):
        UseCaseLUTdq(Iq=np.zeros(1)).get_currents()
    with pytest.raises(ValueError, match="give one or the other"):
        UseCaseLUTdq(Id=np.zeros(1), n_Id=2, Iq=np.zeros(1)).get_currents()


def test_skew():
    """A machine with a rotor skew.

    The table computed without it, its grid widened at the steps of its edges for the currents asked turned by p times
    the largest rotor shift (4 x 3.75 = 15 degrees), the angle recorded in the table.
    """
    machine = load_machine("Toyota_Prius")
    machine.rotor.skew = Skew(type_skew="linear", is_step=True, rate=1, Nstep=3)
    case = UseCaseLUTdq(
        machines=[machine], Id=np.array([-100.0, -50, 0]), Iq=np.array([0.0, 100, 200])
    )
    i_d, i_q = case.get_currents()
    # Id: up to 200 sin(15) = 52 A (corner 0, 200), down to -100 cos(15) - 200 sin(15) = -148 A
    np.testing.assert_allclose(i_d, [-150, -100, -50, 0, 50, 100])
    # Iq: down to -100 sin(15) = -26 A (corner -100, 0), up to 100 sin(15) + 200 cos(15) = 219 A
    np.testing.assert_allclose(i_q, [-100, 0, 100, 200, 300])
    assert case.get_simu().machine.rotor.skew is None
    assert machine.rotor.skew is not None  # The machine given unchanged
    lut = linear_LUTdq(*(values.ravel() for values in np.meshgrid(ID, IQ)))
    lut.simu.machine = load_machine("Toyota_Prius")
    assert case.convert_output(lut).angle_skew_max == pytest.approx(np.radians(3.75))
    # The angle given: 2 x 4 = 8 degrees; 0: no widening
    case.angle_skew_max = np.radians(2)
    np.testing.assert_allclose(case.get_currents()[0], [-150, -100, -50, 0, 50])
    case.angle_skew_max = 0
    np.testing.assert_allclose(case.get_currents()[0], [-100, -50, 0])
    assert case.convert_output(lut).angle_skew_max == 0


def test_magnetic_models():
    """Several magnetic models: an axis of comparison, each model with the settings of the use case."""
    case = USE_CASE.model_copy(update={"magnetic_models": ["MagFEMM", "MagElmer"]})
    axes = case.get_axes()
    assert list(axes) == ["magnetics"]
    mag = axes["magnetics"]["MagElmer"]["mag"]
    assert isinstance(mag, MagElmer) and mag.nb_worker == 4
    assert case.get_variants() == ["MagFEMM", "MagElmer"]
    with pytest.raises(ValueError, match="given twice"):
        USE_CASE.model_copy(
            update={"magnetic_models": ["MagFEMM", "MagFEMM"]}
        ).get_axes()
