"""ImportMeshUnv: meshes of UNV files, triangles, quadrangles or both."""

from os.path import basename, join, splitext

import pytest

from pyleecan.import_data.import_mesh_mat import ImportMeshMat
from pyleecan.mesh.mesh_solution import MeshSolution
from tests.data import TEST_DIR

list_param = [
    {
        "path": "data/mesh/mesh_test_quad_consecutive.unv",
        "n_points": 8,
        "element_types": ["quad"],
        "n_elements": [6],
    },
    {
        "path": "data/mesh/mesh_test_quad.unv",
        "n_points": 8,
        "element_types": ["quad"],
        "n_elements": [6],
    },
    {
        "path": "data/mesh/mesh_test_tri.unv",
        "n_points": 4,
        "element_types": ["triangle"],
        "n_elements": [4],
    },
    {
        "path": "data/mesh/mesh_test_mixte.unv",
        "n_points": 5,
        "element_types": ["triangle", "quad"],
        "n_elements": [4, 1],
    },
    {
        "path": "data/mesh/mesh_test_quad_set82.unv",
        "n_points": 96,
        "element_types": ["quad"],
        "n_elements": [72],
    },
]


@pytest.mark.parametrize(
    "unv_file",
    list_param,
)
def test_import_mesh_unv(unv_file, tmp_path):
    """Check that .unv file are correctly imported."""

    test_obj = ImportMeshMat(
        file_path=join(TEST_DIR, unv_file["path"]),
    )
    mesh = test_obj.get_data()
    assert mesh.node.nb_node == unv_file["n_points"]
    assert list(mesh.element_dict) == unv_file["element_types"]
    assert [
        mesh.element_dict[name].nb_element for name in unv_file["element_types"]
    ] == unv_file["n_elements"]

    meshsol = MeshSolution(dimension=3)
    meshsol.mesh = mesh
    meshsol.plot_mesh(
        save_path=join(tmp_path, splitext(basename(unv_file["path"]))[0] + ".png"),
        is_show_axes=True,
        is_show_fig=False,
    )


def test_import_mesh_unv_without_elements(monkeypatch):
    """A file with nodes and no elements: named (was a NameError)."""
    import numpy as np

    from pyleecan.import_data import import_mesh_unv
    from pyleecan.import_data.import_mesh_unv import ImportMeshUnv

    nodes = {
        "type": 15,
        "node_nums": [1],
        "x": np.zeros(1),
        "y": np.zeros(1),
        "z": np.zeros(1),
    }

    class UFF:
        def __init__(self, path):
            self.path = path

        def read_sets(self):
            return [nodes]

    monkeypatch.setattr(import_mesh_unv, "pyuff", type("pyuff", (), {"UFF": UFF}))
    with pytest.raises(
        ValueError, match=r"mesh.unv: no nodes \(dataset 15\) or no elements"
    ):
        ImportMeshUnv(file_path="mesh.unv").get_data()
