"""MeshMat.get_element_area."""

import numpy as np
import pytest

from pyleecan.mesh.element_mat import ElementMat
from pyleecan.mesh.mesh_mat import MeshMat
from pyleecan.mesh.node_mat import NodeMat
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
