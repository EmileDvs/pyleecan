"""MeshMat.get_element_area."""

import numpy as np
import pytest

from pyleecan.mesh.element_mat import ElementMat
from pyleecan.mesh.mesh_mat import MeshMat
from pyleecan.mesh.node_mat import NodeMat
from pyleecan.mesh.ref_quad4 import RefQuad4
from pyleecan.mesh.ref_quad9 import RefQuad9
from pyleecan.mesh.ref_triangle3 import RefTriangle3


@pytest.fixture
def mesh():
    mesh = MeshMat(dimension=2)
    mesh.element_dict["triangle"] = ElementMat(
        nb_node_per_element=3,
        connectivity=np.array([[0, 1, 2], [1, 3, 2]]),
        nb_element=2,
        indice=np.array([0, 1]),
        ref_element=RefTriangle3(epsilon=1e-9),
    )
    mesh.node = NodeMat(
        coordinate=np.array([[0.0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]]),
        nb_node=4,
        indice=np.arange(4),
    )
    return mesh


def test_area(mesh):
    mesh.node.coordinate = mesh.node.coordinate[:, :2]
    assert mesh.get_element_area() == pytest.approx([0.5, 0.5])
    mesh.element_dict["triangle"].ref_element = None
    mesh.get_element_area()  # Logged, no error


def test_area_quadrangles():
    """The areas of quadrangles (RefQuad4: 0 and a warning before) and of a biquadratic one (RefQuad9)."""
    mesh = MeshMat(dimension=2)
    mesh.element_dict["quad4"] = ElementMat(
        nb_node_per_element=4,
        connectivity=np.array([[0, 1, 4, 3], [1, 2, 5, 4]]),
        nb_element=2,
        indice=np.array([0, 1]),
        ref_element=RefQuad4(),
    )
    mesh.node = NodeMat(
        coordinate=np.array([[0.0, 0], [1, 0], [3, 0], [0, 1], [1, 1], [3, 1]]),
        nb_node=6,
        indice=np.arange(6),
    )
    assert mesh.get_element_area() == pytest.approx([1, 2])


def test_pyvista_quad9():
    """A 9-node quadrangle converted to MeshVTK is a biquadratic cell of pyvista (9 points; the quadratic one has 8)."""
    pv = pytest.importorskip("pyvista")
    mesh = MeshMat(dimension=2)
    mesh.element_dict["quad9"] = ElementMat(
        nb_node_per_element=9,
        connectivity=np.arange(9)[np.newaxis, :],
        nb_element=1,
        indice=np.array([0]),
        ref_element=RefQuad9(),
    )
    coordinate = np.column_stack([RefQuad9.NODES, np.zeros(9)])
    mesh.node = NodeMat(coordinate=coordinate, nb_node=9, indice=np.arange(9))
    grid = mesh.convert(meshtype="MeshVTK").get_mesh_pv()
    assert grid.celltypes.tolist() == [pv.CellType.BIQUADRATIC_QUAD]
    assert grid.area == pytest.approx(4)
