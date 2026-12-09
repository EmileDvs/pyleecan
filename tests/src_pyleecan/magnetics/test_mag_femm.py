"""MagFEMM as a magnetic model.

The time and angle periodicities (the fields rebuilt, the mesh solution in the stator and rotor frames through the
losses computed on it), the skew (slices), the time steps on several workers, the torque of FEMM or of the air gap
(SynRM_001 against Syr-e r29), the solutions of the mesh (solution_list), their plots, the output cleaned. Each setting
is a variant of a use case compared with a reference variant (UseCaseResult.check_variants); the drawing, materials and
solver settings of FEMM: tests/src_pyleecan/interfaces/femm.
"""

import os
from typing import get_args

import numpy as np
import pytest

from pyleecan import load, load_machine
from pyleecan._core.errors import CheckTypeError
from pyleecan._core.lazy_modules import pv
from pyleecan.force import ForceMT, ForceTensor
from pyleecan.interfaces.femm.handlers import femm_version
from pyleecan.loss import LossModelMagnet, LossModelSteinmetz
from pyleecan.machine.skew import Skew
from pyleecan.magnetics import MagElmer, MagFEMM
from pyleecan.magnetics.mag_elmer import ElmerSolutionLabel
from pyleecan.magnetics.mag_femm import FEMMSolutionLabel
from pyleecan.mesh import SolutionData, SolutionVector
from pyleecan.simulation import InputCurrent, OPdq, Simu1
from pyleecan.use_case.reference import relative_error
from tests.src_pyleecan.interfaces.femm.test_femm_pyleecan_draw import RADIAL, femm_case

LOAD = OPdq(N0=1000, Id_ref=-50, Iq_ref=100)
"""Operating point of the Toyota Prius (230.7 N.m)"""

LOSSES = {
    "stator core": LossModelSteinmetz(group="stator core"),
    "rotor core": LossModelSteinmetz(group="rotor core"),
    "rotor magnets": LossModelMagnet(group="rotor magnets"),
}
"""Losses computed on the mesh solution: the stator core in the stator frame, the rotor core and magnets in the rotor
frame"""

LOSS_PATHS = [f"loss.loss_dict.{name}.scalar_value" for name in LOSSES]
"""Paths of the losses in the output"""

AGSF = "force.AGSF.components.radial"
"""Radial air gap surface force (ForceMT)"""

FRAMES = ("_S", "_R")
"""Suffixes of the solutions in the stator and rotor frames"""


def prius(name, axes, **mag):
    """Toyota Prius at LOAD, 16 time steps, coarse mesh, both periodicities.

    The keyword arguments replace the fields of MagFEMM.
    """
    mag = {"is_periodicity_t": True, "Kmesh_fineness": 0.5} | mag
    return femm_case(name, "Toyota_Prius", axes, op=LOAD, Nt_tot=16, **mag)


@pytest.mark.femm
def test_periodicity():
    """The time and angle periodicities give the fields of the whole machine over the whole period.

    Air gap flux density and surface force, torque, flux of the windings, and the losses of the mesh solution in the
    stator frame (stator core) and in the rotor frame (rotor core, magnets), each frame with its own periodicity.
    """
    time = {"whole period": {"mag": {"is_periodicity_t": False}}, "periodic": {}}
    angle = {"whole machine": {"mag": {"is_periodicity_a": False}}, "periodic": {}}
    case = prius("periodicity", {"time": time, "angle": angle}, loss_dict=LOSSES)
    case.force = ForceMT()  # The air gap surface force of the fields rebuilt
    result = case()
    assert result.variants[0] == "whole period, whole machine"
    paths = ["mag.Tem", RADIAL, "mag.Phi_wind.Stator-0", AGSF, *LOSS_PATHS]

    # Time periodicity on a symmetry of the machine (its mesh repeated): the values of the whole period
    errors = result.compare_variants(paths, reference="whole period, periodic")
    for path in paths:
        assert errors[path]["periodic, periodic"] < 1e-6, path

    # Time periodicity on the whole machine: the field of another part of the mesh (not repeated), within its
    # accuracy
    errors = result.compare_variants(paths)
    for path in paths:
        assert errors[path]["periodic, whole machine"] < (
            0.06 if path == RADIAL else 1e-3
        ), path

    # Angle periodicity: another mesh, within its accuracy (the radial flux density locally)
    result.check_variants(
        {"mag.Tem_av": 0.01, RADIAL: 0.12, "mag.Phi_wind.Stator-0": 0.01}
    )
    result.check_variants(dict.fromkeys(LOSS_PATHS, 0.02))


@pytest.mark.femm
def test_skew():
    """A step skew of two slices against the two slices simulated without skew.

    A step skew of two slices: the torque and flux of the windings the mean of the ones of the two slices simulated
    without skew, the rotor turned by the angle of each slice (the currents on the d axis of the machine); the air gap
    flux density of each slice along z; the torque ripple reduced.
    """
    skew = Skew(type_skew="linear", is_step=True, Nstep=2)
    machine = load_machine("Toyota_Prius")
    angles, z_list = skew.comp_pattern(lam=machine.rotor, machine=machine)
    angle_initial = machine.comp_angle_rotor_initial()
    variants = {"skew": {"machine": {"rotor": {"skew": skew}}}}
    for angle in sorted(set(angles)):
        variants[f"slice {np.degrees(angle):.2f}°"] = {
            "input": {"angle_rotor_initial": angle_initial + angle}
        }
    result = prius("skew", {"rotor": variants})()
    skewed, *slices = (result.get_output(label).mag for label in variants)

    # Torque and flux of the windings: the mean of the slices
    for name, axes in (("Tem", ["time"]), ("Phi_wind", ["time", "phase"])):
        fields = []
        for mag in (skewed, *slices):
            field = getattr(mag, name)
            field = field["Stator-0"] if name == "Phi_wind" else field
            fields.append(field.get_along(*axes)[field.symbol])
        assert relative_error(fields[0], np.mean(fields[1:], axis=0)) < 1e-6, name
    assert skewed.Tem_rip_pp < 0.2 * min(mag.Tem_rip_pp for mag in slices)

    # Air gap flux density along z: the one of the slice at each z (the angles of the pattern)
    B = skewed.B.components["radial"]
    assert np.allclose(B.get_axes("z")[0].get_values(), z_list)
    for index, angle in enumerate(angles):
        mag = slices[sorted(set(angles)).index(angle)]
        expected = mag.B.components["radial"].get_along("time", "angle")["B_{rad}"]
        value = B.get_along("time", "angle", f"z[{index}]")["B_{rad}"]
        assert relative_error(value, expected) < 1e-6, index


@pytest.mark.femm
def test_nb_worker():
    """The time steps on one or several workers (more workers than time steps: some idle).

    The same fields, mesh solution and losses (each worker starts its first step from no solution: precision of the
    solver).
    """
    workers = {
        "1 worker": {"mag": {"nb_worker": 1}},
        "3 workers": {"mag": {"nb_worker": 3}},
        "8 workers": {},
    }
    result = prius("workers", {"workers": workers}, nb_worker=8, loss_dict=LOSSES)()
    result.check_variants(
        {"mag.Tem": 1e-4, RADIAL: 1e-4, "mag.Phi_wind.Stator-0": 1e-4}
    )
    result.check_variants(dict.fromkeys(LOSS_PATHS, 1e-4))


def test_nb_worker_default():
    """None by default: the logical cores (FEMM gains from hyper-threading); a number given kept."""
    assert MagFEMM().nb_worker is None
    assert MagFEMM().get_nb_worker() == (os.cpu_count() or 1)
    assert MagFEMM(nb_worker=3).get_nb_worker() == 3


@pytest.mark.femm
def test_type_torque():
    """The torque of FEMM against the one of the Maxwell stress tensor in the air gap.

    FEMM: weighted stress tensor on the rotor; within 0.5 % for the mean value and at each time step, the same ripple;
    two computations (not the same values).
    """
    torque = {"MST": {}, "model": {"mag": {"type_torque": "model"}}}
    result = prius("type_torque", {"torque": torque}, nb_worker=4)()
    result.check_variants({"mag.Tem_av": 5e-3, "mag.Tem": 5e-3, "mag.Tem_rip_pp": 0.05})
    MST, model = (result.get_output(label).mag for label in torque)
    assert MST.Tem_av == pytest.approx(230.7, rel=0.03)  # FEMM 5.0
    assert not np.array_equal(model.Tem.values, MST.Tem.values)


@pytest.mark.femm
@pytest.mark.parametrize(
    "Phi0, expected", [(45, 19.75), (60, 23.75), (90, -0.21), (120, -23.73)]
)
def test_synrm_torque(Phi0, expected):
    """Mean torque of SynRM_001 (reluctance torque only) against Syr-e r29 within 5 %.

    Same machine and current as tests/validation/test_femm_torque.py (its curve of 16 current angles): 28.69 A peak,
    1/6 of a revolution (the period of the ripple), 3 time steps; FEMM 5.0 gives 3 to 4 % less.
    """
    machine = load_machine("SynRM_001")

    # Stator current at its angle, 50 Hz [A rms]
    op = OPdq(N0=60 * 50 / machine.stator.get_pole_pair_number(), felec=50)
    op.set_I0_Phi0(I0=28.6878 / np.sqrt(2), Phi0=np.radians(Phi0))

    # Simulate a sixth of a revolution with the B(H) curves of the laminations
    simu = Simu1(name="test_synrm_torque", machine=machine)
    simu.input = InputCurrent(OP=op, Nt_tot=3, Nrev=1 / 6, Na_tot=2016)
    simu.mag = MagFEMM(type_BH_stator=0, type_BH_rotor=0, is_periodicity_a=True)
    simu.force = None
    Tem_av = float(simu.run().mag.Tem_av)
    assert Tem_av == pytest.approx(expected, rel=0.05, abs=0.3)


def test_solution_labels():
    """The labels of SOLUTIONS, the defaults, a label refused at construction and on assignment."""
    assert set(MagFEMM.SOLUTIONS) == set(get_args(FEMMSolutionLabel))
    assert set(MagElmer.SOLUTIONS) == set(get_args(ElmerSolutionLabel))
    # Default: the solutions of the loss models (FEMM), all four (Elmer)
    assert MagFEMM().solution_list == ["B", "A_z^{element}"]
    assert MagElmer().solution_list == ["B", "A", "H", "J"]

    # Unknown labels refused
    with pytest.raises(CheckTypeError):
        MagFEMM(solution_list=["B", "mu"])
    mag = MagFEMM()
    with pytest.raises(CheckTypeError):
        mag.solution_list = ["A"]  # The label of Elmer
    assert mag.solution_list == ["B", "A_z^{element}"]
    with pytest.raises(CheckTypeError):
        MagElmer(solution_list=["A_z"])  # A label of FEMM


@pytest.mark.femm
def test_every_solution():
    """Each kind of FEMM solution in both frames.

    Vectors (B, H, mu: x and y), values of the elements (energy density, vector potential), vector potential of the
    nodes.
    """
    labels = list(MagFEMM.SOLUTIONS)
    case = prius(
        "solutions", {}, solution_list=labels, nb_worker=2, is_get_meshsolution=True
    )
    case.input.Nt_tot = 4
    meshsolution = case().output.mag.meshsolution
    assert set(meshsolution.keys()) == {
        label + sfx for label in labels for sfx in FRAMES
    }

    for sfx in FRAMES:
        # Vectors of the elements
        for label in ("B", "H", "\\mu"):
            solution = meshsolution[label + sfx]
            assert isinstance(solution, SolutionVector), label
            assert solution.type_element == "triangle"
            assert set(solution.field.components) == {"comp_x", "comp_y"}

        # Values of the elements and of the nodes
        Nelem = meshsolution["B" + sfx].field.components["comp_x"].values.shape[1]
        for label, type_element in (
            ("w_{mag}", "triangle"),
            ("A_z^{element}", "triangle"),
            ("A_z", "node"),
        ):
            solution = meshsolution[label + sfx]
            assert isinstance(solution, SolutionData), label
            assert solution.type_element == type_element
            assert solution.field.values.shape[0] == 4  # Time steps
        assert meshsolution["A_z^{element}" + sfx].field.values.shape[1] == Nelem
        assert meshsolution["A_z" + sfx].field.values.shape[1] != Nelem

    # The relative permeability: 1 in the air gap, larger in the iron
    mu = meshsolution["\\mu_S"].field.components["comp_x"].values
    assert np.nanmin(mu) == pytest.approx(1, rel=1e-3) and np.nanmax(mu) > 100
    if femm_version() == "5.0":
        # The energy density and mu_y given by FEMM 5.0 only (NaN with FEMM 4.2)
        w_mag = meshsolution["w_{mag}_S"].field.values
        assert np.all(np.isfinite(w_mag)) and np.all(w_mag >= 0) and w_mag.max() > 0
        mu_y = meshsolution["\\mu_S"].field.components["comp_y"].values
        assert np.all(np.isfinite(mu_y))


@pytest.mark.femm
@pytest.mark.parametrize("nb_worker", [1, 2])
def test_solutions_kept(nb_worker):
    """Only the labels asked in the mesh solution, with one worker and over several workers."""
    case = prius(
        "solutions",
        {},
        solution_list=["H", "w_{mag}"],
        nb_worker=nb_worker,
        is_get_meshsolution=True,
    )
    case.input.Nt_tot = 4
    meshsolution = case().output.mag.meshsolution
    assert set(meshsolution.keys()) == {"H_S", "H_R", "w_{mag}_S", "w_{mag}_R"}


@pytest.mark.femm
def test_force_tensor_needs():
    """ForceTensor needs B, H and mu: the default solution_list has neither H nor mu."""
    case = prius("tensor", {}, is_get_meshsolution=True)
    case.input.Nt_tot = 4
    case.force = ForceTensor(is_periodicity_a=False, is_periodicity_t=False)
    with pytest.raises(KeyError, match="ForceTensor needs B, H and"):
        case()


@pytest.mark.femm
def test_plots(tmp_path):
    """The mesh solution of a skewed machine plotted.

    Its groups, a time step, a slice, a frequency, the field lines of A_z; the same after the output saved and loaded;
    the output cleaned.
    """
    machine = load_machine("Benchmark")
    machine.rotor.skew = Skew(type_skew="linear", is_step=True, Nstep=2)
    case = femm_case(
        "plots",
        machine,
        {},
        Nt_tot=3,
        Na_tot=256,
        is_periodicity_a=False,
        is_get_meshsolution=True,
        solution_list=["B", "H", "\\mu", "A_z"],
        Kmesh_fineness=0.5,
    )
    output = case().output
    mesh = output.mag.get_meshsolution()
    figures = {
        "mesh": lambda path: mesh.plot_mesh(save_path=path, is_show_fig=False),
        "mesh interface": lambda path: mesh.get_group(
            ["stator core", "/", "airgap", "stator winding"]
        ).plot_mesh(save_path=path, is_show_fig=False),
        "B": lambda path: mesh.plot_contour(
            label="B", save_path=path, is_show_fig=False
        ),
        "mu rotor": lambda path: mesh.get_group(
            ["rotor core", "rotor magnets"]
        ).plot_contour(label="\\mu", save_path=path, is_show_fig=False),
        "H time 2": lambda path: mesh.plot_contour(
            "time[2]", label="H", save_path=path, is_show_fig=False
        ),
        "H freqs 1": lambda path: mesh.plot_contour(
            "freqs[1]", label="H", save_path=path, is_show_fig=False
        ),
        "B lines slice 1": lambda path: output.plot_B_mesh(
            "time[2]", "indice", "z[1]", save_path=path
        ),
    }
    for name, plot in figures.items():
        plot(str(tmp_path / f"{name}.png"))
    assert len(list(tmp_path.glob("*.png"))) == len(figures)

    # In a plotter given (its scalar bar was not set: NameError), animated over the time steps with its field lines
    plotter = pv.Plotter(off_screen=True)
    output.plot_B_mesh(
        "time[2]",
        "indice",
        "z[1]",
        pv_plotter=plotter,
        save_path=str(tmp_path / "given.png"),
    )
    output.plot_B_mesh(
        "time", "indice", "z[1]", is_animated=True, save_path=str(tmp_path / "B.gif")
    )
    assert (tmp_path / "given.png").is_file() and (tmp_path / "B.gif").is_file()

    # Saved and loaded: the same mesh solution, plotted
    output.save(tmp_path / "output.json")
    loaded = load(tmp_path / "output.json")
    assert loaded.mag.get_meshsolution() == mesh
    loaded.mag.get_meshsolution().plot_contour(
        label="B", save_path=str(tmp_path / "loaded.png"), is_show_fig=False
    )
    assert (tmp_path / "loaded.png").is_file()

    # Cleaned (level 3): the mesh solution, the air gap flux density and the torque removed, its mean kept
    output.mag.clean(3)
    assert (
        output.mag.meshsolution is None
        and output.mag.B is None
        and output.mag.Tem is None
    )
    assert output.mag.Tem_av is not None


@pytest.mark.femm
def test_rag_enforced_with_sliding_band(caplog):
    """Rag_enforced is ignored with the sliding band (the flux density of the band): said by a warning."""
    simu = Simu1(name="rag_sliding_band", machine=load_machine("Toyota_Prius"))
    simu.input = InputCurrent(
        OP=OPdq(N0=1000, Id_ref=0, Iq_ref=0), Nt_tot=1, Na_tot=512
    )
    simu.mag = MagFEMM(
        is_periodicity_a=True, is_periodicity_t=False, Rag_enforced=0.0805
    )
    simu.run()
    assert "Rag_enforced (0.0805 m) is ignored with the sliding band" in caplog.text
