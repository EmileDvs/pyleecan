"""WMeshSolution: the groups and color range of a mesh solution."""

import numpy as np
from PySide6.QtCore import Qt

from pyleecan.gui.widgets.w_mesh_solution.w_mesh_solution import WMeshSolution
from pyleecan.mesh import ElementMat, MeshMat, MeshSolution, NodeMat, SolutionMat


def test_mesh_solution(qapp):
    """The widget used members removed from MeshSolution."""
    # Build a square of two triangles, a group of one
    mesh = MeshMat(
        dimension=2,
        element_dict={"triangle": ElementMat(nb_node_per_element=3)},
        node=NodeMat(),
    )
    for coord in ([0, 0], [1, 0], [1, 1], [0, 1]):
        mesh.node.add_node(coord)
    mesh.add_element([0, 1, 2], "triangle")
    mesh.add_element([0, 2, 3], "triangle")
    solution = SolutionMat(
        label="B",
        field=np.array([[1.0, 2.0]]),
        indice=[0, 1],
        axis_name=["time", "indice"],
        axis_size=[1, 2],
    )
    meshsolution = MeshSolution(
        mesh=mesh, solution_dict={"B": solution}, group={"half": [0]}, dimension=2
    )
    widget = WMeshSolution(meshsolution)
    assert widget._vmax == 2

    # Select the group: the range of its element only
    items = widget.groupSelection.items()
    items.item(1).setCheckState(Qt.CheckState.Checked)
    items.item(0).setCheckState(Qt.CheckState.Unchecked)
    widget.onSelectionChanged()
    assert widget.groupSelection.currentData() == ["half"]
    widget.resetRange()
    assert widget._vmax == 1
