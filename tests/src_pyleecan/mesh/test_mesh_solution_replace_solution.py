"""MeshSolution.replace_solution and item assignment."""

import numpy as np
import pytest

from pyleecan.mesh.element_mat import ElementMat
from pyleecan.mesh.mesh_mat import MeshMat
from pyleecan.mesh.mesh_solution import MeshSolution
from pyleecan.mesh.node_mat import NodeMat
from pyleecan.mesh.ref_triangle3 import RefTriangle3
from pyleecan.mesh.solution_mat import SolutionMat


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


def test_replace_solution(mesh):
    """Infinite recursion before."""
    first = SolutionMat(label="B", field=np.zeros(4))
    second = SolutionMat(label="B", field=np.ones(4))
    meshsol = MeshSolution(mesh=mesh, solution_dict={"B": first})
    meshsol["B"] = second
    assert meshsol["B"].field.tolist() == [1, 1, 1, 1]
    meshsol.replace_solution(first)
    assert meshsol["B"].field.tolist() == [0, 0, 0, 0]
