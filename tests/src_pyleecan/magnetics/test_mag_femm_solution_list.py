"""Solutions of the mesh of the magnetic models (``solution_list``): the labels checked, each kind of FEMM solution in
the mesh solution, only the labels asked kept over the workers, the message of ForceTensor without H or mu.
"""

from typing import get_args

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan._core.errors import CheckTypeError
from pyleecan.force import ForceTensor
from pyleecan.interfaces.femm.handlers import femm_version
from pyleecan.magnetics import MagElmer, MagFEMM
from pyleecan.magnetics.mag_elmer import ElmerSolutionLabel
from pyleecan.magnetics.mag_femm import FEMMSolutionLabel
from pyleecan.mesh import SolutionData, SolutionVector
from pyleecan.simulation import InputCurrent, OPdq, Simu1

FRAMES = ("_S", "_R")
"""Suffixes of the solutions in the stator and rotor frames"""


def simulation(mag):
    """Simulation of the Toyota Prius at one operating point, 4 time steps, coarse mesh."""
    simu = Simu1(name="solution_list", machine=load_machine("Toyota_Prius"))
    simu.input = InputCurrent(
        OP=OPdq(N0=1000, Id_ref=-50, Iq_ref=100), Nt_tot=4, Na_tot=1024
    )
    simu.mag = mag
    return simu


def mag_femm(**kwargs):
    """FEMM model with its mesh solution, periodicities, coarse mesh."""
    return MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        Kmesh_fineness=0.5,
        is_get_meshsolution=True,
        **kwargs,
    )


def test_labels():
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
    """Each kind of FEMM solution in both frames: vectors (B, H, mu: x and y), values of the elements (energy
    density, vector potential), vector potential of the nodes.
    """
    labels = list(MagFEMM.SOLUTIONS)
    output = simulation(mag_femm(solution_list=labels, nb_worker=2)).run()
    meshsolution = output.mag.meshsolution
    assert set(meshsolution.keys()) == {label + sfx for label in labels for sfx in FRAMES}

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
def test_labels_kept(nb_worker):
    """Only the labels asked in the mesh solution, with one worker and over several workers."""
    mag = mag_femm(solution_list=["H", "w_{mag}"], nb_worker=nb_worker)
    meshsolution = simulation(mag).run().mag.meshsolution
    assert set(meshsolution.keys()) == {"H_S", "H_R", "w_{mag}_S", "w_{mag}_R"}


@pytest.mark.femm
def test_force_tensor_needs():
    """ForceTensor needs B, H and mu: the default solution_list has neither H nor mu."""
    simu = simulation(mag_femm())
    simu.force = ForceTensor(is_periodicity_a=False, is_periodicity_t=False)
    with pytest.raises(KeyError, match="ForceTensor needs B, H and"):
        simu.run()
