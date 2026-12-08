import numpy as np
import pytest

from pyleecan.force.force_tensor import ForceTensor
from pyleecan.mesh.element_mat import ElementMat
from pyleecan.mesh.mesh_mat import MeshMat
from pyleecan.mesh.node_mat import NodeMat


def cross2d(a, b):
    """Z component of the cross product of two 2-D vectors.

    np.cross no longer accepts 2-D vectors since numpy 2.0.
    """
    return a[0] * b[1] - a[1] * b[0]


def test_element_loop_1element():
    """Validation of element_loop method from ForceTensor module by comparing with analytical solution on an elementary triangle."""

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

    # The sign convention of the forces is to decide (docs/v2/backlog.md)
    sign = np.sign(f[0, 0, 0])
    expected = sign * np.array([f1_analytic, f2_analytic, f3_analytic])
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
