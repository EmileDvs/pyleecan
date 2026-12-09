import csv
from os.path import join

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.force.force_tensor import ForceTensor
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.mesh.element_mat import ElementMat
from pyleecan.mesh.mesh_mat import MeshMat
from pyleecan.mesh.node_mat import NodeMat
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1
from tests.data import TEST_DATA_DIR


def cross2d(a, b):
    """Z component of the cross product of two 2-D vectors.

    np.cross no longer accepts 2-D vectors since numpy 2.0.
    """
    return a[0] * b[1] - a[1] * b[0]


def test_element_loop_1element():
    """Nodal forces of the magnetostrictive tensor on a triangle against their analytical values.

    The forces are the divergence of the tensor (f = div T, as for the Maxwell tensor): with M along x and alpha1 +
    alpha2 > 0, they stretch the triangle along M, and the reference forces of the Benchmark have this sign
    (test_comp_force_nodal_benchmark). The analytical values of v1 had the opposite sign: the convention to check in
    the article (docs/developer/v2/backlog.md).
    """

    # Mesh object
    mesh = MeshMat()
    mesh.element_dict["triangle3"] = ElementMat(nb_node_per_element=3)
    mesh.node = NodeMat()

    mesh.node.add_node(np.array([0, 0]))
    mesh.node.add_node(np.array([1, 0]))
    mesh.node.add_node(np.array([0, 1]))

    nodes_test = np.array([0, 1, 2])
    mesh.add_element(nodes_test, "triangle3")

    indice = [0]

    # Physical quantities
    dim = 2
    Nt_tot = 1

    mu = 1
    Be = np.array([[[mu / 2, 0]]])
    He = np.array([[[-1 / 2, 0]]])
    mue = np.array([[mu]])

    alphaij = [[1, 0, 0], [1, 0, 0]]

    alpha1 = 1
    alpha2 = 1

    # Computation
    tensor = ForceTensor(tensor={"magnetostriction": True})

    f, _connect = tensor.element_loop(mesh, Be, He, mue, indice, dim, Nt_tot, alphaij)

    # Pressure of the magnetostrictive tensor, half of the force of an edge on each node
    mu_0 = 4 * np.pi * 1e-7
    pressure = mu_0 * (Be[0, 0, 0] / mu_0 - He[0, 0, 0]) ** 2
    f1_analytic = 1 / 2 * pressure * np.array([alpha1 + alpha2, alpha2])
    f2_analytic = 1 / 2 * pressure * np.array([-(alpha1 + alpha2), 0])
    f3_analytic = 1 / 2 * pressure * np.array([0, -alpha2])

    # Take the forces of the divergence of the tensor: the opposite of the values of v1
    expected = -np.array([f1_analytic, f2_analytic, f3_analytic])
    np.testing.assert_allclose(f[:, :, 0], expected, atol=1e-6)
    np.testing.assert_allclose(f.sum(axis=0), 0, atol=1e-6)

    # print("test_element_loop succeeded")


def test_element_loop_one_type():
    """The nodal forces on a mesh of one type of element.

    None or two types refused (the indices of the elements are the ones of one type; the forces were reset for each
    type, an unbound result without element).
    """
    tensor = ForceTensor()
    mesh = MeshMat()
    mesh.node = NodeMat()
    B = H = np.zeros((1, 2, 1))
    mu = np.ones((1, 1))
    with pytest.raises(NotImplementedError, match=r"one type of element, not \[\]"):
        tensor.element_loop(mesh, B, H, mu, [0], 2, 1)
    mesh.element_dict["triangle3"] = ElementMat(nb_node_per_element=3)
    mesh.element_dict["quad4"] = ElementMat(nb_node_per_element=4)
    with pytest.raises(NotImplementedError, match="'triangle3', 'quad4'"):
        tensor.element_loop(mesh, B, H, mu, [0], 2, 1)


def test_comp_magnetostrictive_tensor_1element():
    """Validation of comp_magnetostrictive_tensor method from ForceTensor module by comparing with analytical solution on an elementary triangle."""

    # Physical quantities
    dim = 2
    Nt_tot = 1

    mu_0 = 4 * np.pi * 1e-7
    mu = 1
    Be = np.array([[[mu / 2, 0]]])
    He = np.array([[[-1 / 2, 0]]])
    mue = np.array([[mu]])

    Me = np.reshape(Be / mue - He, (dim, 1, Nt_tot))

    alphaij = [[1, 0, 0], [1, 0, 0]]

    alpha1 = 1
    alpha2 = 1

    # Computation
    tensor = ForceTensor()

    tensor_comp = tensor.comp_magnetostrictive_tensor(
        Me, Nt_tot, alphaij
    )  # Should be equal to -alpha1*mu*MM' - alpha2*mu*M²*I2

    assert tensor_comp[0, 0, 0] == -mu_0 * (alpha1 + alpha2)
    assert tensor_comp[0, 1, 0] == 0
    assert tensor_comp[1, 0, 0] == 0
    assert tensor_comp[1, 1, 0] == -mu_0 * alpha2

    # print("test_comp_magnetostrictive_tensor succeeded")

    # test_comp_magnetostrictive_tensor_1element()
    # test_element_loop_1element()


def test_tensor_default():
    """No magnetostriction by default, a None of a file loads as the default."""
    from pyleecan import load

    assert ForceTensor().tensor == {}
    assert load({"__class__": "ForceTensor", "tensor": None}).tensor == {}


@pytest.mark.femm
def test_comp_force_nodal_benchmark():
    """Magnetostrictive nodal forces of the stator of the Benchmark (magnets only) against a reference of v1.

    The reference (Benchmark_model_stator_ms.csv) has another mesh (FEMM 4.2) and its rotor half a pole pitch further
    than the initial angle of v2. The forces compared are the resultants on the teeth of 12 sectors (the sum of the
    nodal forces of a region, its boundary traction: independent of the mesh), radial and tangential, by their
    direction (cosine 0.957) and size (7 % larger). The opposite sign never matches (cosine -0.6 at best over the
    rotor positions): the reference has the sign of the code.
    """
    # Run the magnetic and force models (linear materials, B, H and mu of the stator kept)
    machine = load_machine("Benchmark")
    simu = Simu1(name="test_comp_force_nodal_benchmark", machine=machine)
    simu.input = InputCurrent(
        OP=OPdq(N0=1200, Id_ref=0, Iq_ref=0), Ir=None, Na_tot=2**6, Nt_tot=1
    )
    # Rotor position of the reference: half a pole pitch after the initial angle [rad]
    simu.input.angle_rotor_initial = machine.comp_angle_rotor_initial() + np.pi / (
        2 * machine.get_pole_pair_number()
    )
    simu.elec = None
    simu.mag = MagFEMM(
        type_BH_stator=1,
        type_BH_rotor=1,
        is_periodicity_a=False,
        is_periodicity_t=False,
        is_get_meshsolution=True,
        solution_list=["B", "H", r"\mu"],
        is_sliding_band=False,
    )
    simu.force = ForceTensor(
        is_periodicity_a=False,
        is_periodicity_t=False,
        tensor={"magnetostriction": True},
    )
    out = simu.run()
    assert out.force.meshsolution is not None  # set by ForceTensor
    field = out.force.meshsolution.get_solution(label="F").field
    xy = out.force.meshsolution.mesh.node.coordinate
    force = np.stack(
        [field.components[c].values[0] for c in ("comp_x", "comp_y")], axis=1
    )

    # Check the balance of the forces of the stator (a tensor inside the iron only)
    np.testing.assert_allclose(force.sum(axis=0), 0, atol=1e-6 * np.abs(force).sum())

    # Read the reference nodal forces (coordinates in mm, forces in N/mm)
    with open(
        join(TEST_DATA_DIR, "Benchmark_model_stator_ms.csv"), encoding="utf-8"
    ) as file:
        rows = list(csv.reader(file))[3:]
    xy_ref = np.array([[float(row[1]), float(row[2])] for row in rows]) * 1e-3
    force_ref = np.array([[float(row[3]), float(row[4])] for row in rows]) * 1e3

    # Compare the resultants on the teeth of each sector (below the yoke)
    stator = machine.stator
    R_teeth = stator.Rint + 0.9 * stator.slot.comp_height(lam=stator)  # [m]
    computed = _sector_resultants(xy, force, R_teeth, stator.slot.Zs)
    reference = _sector_resultants(xy_ref, force_ref, R_teeth, stator.slot.Zs)
    cosine = computed @ reference / np.linalg.norm(computed) / np.linalg.norm(reference)
    assert cosine > 0.9
    assert np.linalg.norm(computed) / np.linalg.norm(reference) == pytest.approx(
        1, rel=0.2
    )


def _sector_resultants(xy, force, R_max, Nsector):
    """Radial and tangential resultants of the nodal forces below the radius R_max, in Nsector angular sectors."""
    z = xy[:, 0] + 1j * xy[:, 1]
    is_tooth = np.abs(z) < R_max
    sector = ((np.angle(z[is_tooth]) + np.pi) // (2 * np.pi / Nsector)).astype(int)
    sector %= Nsector

    # Project the force of each node on the radial and tangential directions of its sector
    angle = -np.pi + (sector + 0.5) * 2 * np.pi / Nsector
    f = (force[is_tooth, 0] + 1j * force[is_tooth, 1]) * np.exp(-1j * angle)
    radial = np.bincount(sector, f.real, minlength=Nsector)
    tangential = np.bincount(sector, f.imag, minlength=Nsector)
    return np.concatenate((radial, tangential))
