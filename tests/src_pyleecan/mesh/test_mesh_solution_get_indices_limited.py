import numpy as np

from pyleecan.mesh.element_mat import ElementMat
from pyleecan.mesh.mesh_mat import MeshMat
from pyleecan.mesh.mesh_solution import MeshSolution
from pyleecan.mesh.node_mat import NodeMat
from pyleecan.mesh.solution_mat import SolutionMat


def test_get_indices_limited_without_groups():
    """The triangles reaching the limit, in all the mesh without groups (was an empty group)."""
    mesh = MeshMat()
    mesh.node = NodeMat()
    for point in [[0, 0], [1, 0], [1, 1], [2, 1], [2, 2]]:
        mesh.node.add_node(np.array(point))
    mesh.element_dict["triangle"] = ElementMat(nb_node_per_element=3)
    for element in [[0, 1, 2], [1, 2, 3], [2, 3, 4]]:
        mesh.add_element(np.array(element), "triangle")
    mesh.element_dict["triangle"].indice = np.array([11, 12, 13])

    # Field of 2 components on 2 time steps: magnitude 1, 5 and 2 [T]
    magnitude = np.array([1, 5, 2])
    field = np.zeros((2, 3, 2))
    field[:, :, 0] = magnitude
    solution = SolutionMat(
        field=field,
        axis_name=["time", "indice", "component"],
        axis_size=[2, 3, 2],
        indice=np.array([11, 12, 13]),
        type_element="triangle",
        label="B",
    )
    meshsol = MeshSolution(mesh=mesh, solution_dict={"B": solution})
    meshsol.group = {"stator core": np.array([11, 12])}

    assert list(meshsol.get_indices_limited(label="B", max_value=1.5)) == [12, 13]
    assert list(
        meshsol.get_indices_limited(label="B", group_names="stator core", max_value=1.5)
    ) == [12]
