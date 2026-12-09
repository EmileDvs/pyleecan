import numpy as np
import pytest

from pyleecan._core.lazy_modules import pv
from pyleecan.interfaces.pyvista.pv_plotter_pyleecan import pv_plotter_pyleecan
from pyleecan.mesh.element_mat import ElementMat
from pyleecan.mesh.mesh_mat import MeshMat
from pyleecan.mesh.mesh_solution import MeshSolution
from pyleecan.mesh.node_mat import NodeMat
from pyleecan.mesh.solution_mat import SolutionMat


def test_plot_contour_1group(tmp_path):
    mesh = MeshMat(dimension=3)
    mesh.node = NodeMat()
    mesh.node.add_node([0, 0, 0])
    mesh.node.add_node([0, 1, 0])
    mesh.node.add_node([1, 0, 0])
    mesh.node.add_node([1, 1, 0])
    mesh.node.add_node([2, 1, 0])

    mesh.element_dict["triangle"] = ElementMat(nb_node_per_element=3)
    mesh.add_element([0, 1, 2], "triangle")
    mesh.add_element([1, 2, 3], "triangle")
    mesh.add_element([2, 3, 4], "triangle")
    mesh.element_dict["triangle"].indice = np.array([11, 12, 13])

    solution = SolutionMat(
        field=np.array([[1, 2, 3], [2, 3, 4], [2, 3, 4], [2, 3, 4], [2, 3, 4]])
    )
    solution.axis_name = ["time", "indice"]
    solution.axis_size = [5, 3]
    solution.indice = np.array([11, 12, 13])
    solution.type_element = "triangle"
    solution.label = "B"

    MSol = MeshSolution(mesh=mesh, solution_dict={solution.label: solution})
    MSol.group = {"stator core": np.array([11, 12])}

    MSol.plot_contour(is_show_fig=False, save_path=tmp_path / "plot_mesh.png")
    Msol_stator = MSol.get_group("stator core")
    Msol_stator.plot_contour(
        is_show_fig=False,
        save_path=tmp_path / "plot_mesh_stator.png",
    )

    # In a plotter given (its scalar bar was not set: NameError)
    MSol.plot_contour(
        pv_plotter=pv.Plotter(off_screen=True),
        is_show_fig=False,
        save_path=tmp_path / "plot_given.png",
    )
    assert {path.name for path in tmp_path.iterdir()} == {
        "plot_mesh.png",
        "plot_mesh_stator.png",
        "plot_given.png",
    }


def test_plot_contour_2group(tmp_path):
    mesh = MeshMat()
    mesh.element_dict["triangle"] = ElementMat(nb_node_per_element=3)
    mesh.node = NodeMat()
    mesh.node.add_node(np.array([0, 0]))
    mesh.node.add_node(np.array([1, 0]))
    mesh.node.add_node(np.array([1, 2]))
    mesh.node.add_node(np.array([2, 3]))
    mesh.node.add_node(np.array([3, 3]))

    mesh.node.add_node(np.array([-1, 0]))
    mesh.node.add_node(np.array([-1, -2]))
    mesh.node.add_node(np.array([-2, -3]))
    mesh.node.add_node(np.array([-3, -3]))

    mesh.add_element(np.array([0, 1, 2]), "triangle")
    mesh.add_element(np.array([1, 2, 3]), "triangle")
    mesh.add_element(np.array([4, 2, 3]), "triangle")
    mesh.add_element(np.array([0, 5, 6]), "triangle")
    mesh.add_element(np.array([5, 6, 7]), "triangle")
    mesh.add_element(np.array([8, 6, 7]), "triangle")

    mesh.element_dict["triangle"].indice = np.array([11, 12, 13, 98, 100, 101])

    solution = SolutionMat(
        field=np.array(
            [[1, 2, 3], [2, 3, 4], [2, 3, 4], [2, 3, 4], [2, 3, 4], [7, 8, 9]]
        )
    )
    solution.axis_name = ["indice", "time"]
    solution.axis_size = [6, 3]
    solution.indice = np.array([11, 12, 13, 98, 100, 101])
    solution.type_element = "triangle"
    solution.label = "B"

    meshsol = MeshSolution()
    meshsol.mesh = mesh
    meshsol.solution_dict = {solution.label: solution}
    meshsol.group = dict()
    meshsol.group["stator"] = np.array([11])
    meshsol.group["rotor"] = np.array([98, 100, 101])

    meshsol.plot_contour(is_show_fig=False, save_path=tmp_path / "plot_mesh.png")
    group = meshsol.get_group(["stator", "rotor"])
    assert group.mesh.get_element_nb() == 4
    group.plot_contour(
        is_show_fig=False,
        save_path=tmp_path / "plot_mesh_stator.png",
    )
    assert {path.name for path in tmp_path.iterdir()} == {
        "plot_mesh.png",
        "plot_mesh_stator.png",
    }


def _mesh_solution():
    """MeshSolution of 3 triangles with a scalar field on 5 time steps."""
    mesh = MeshMat(dimension=3)
    mesh.node = NodeMat()
    for point in [[0, 0, 0], [0, 1, 0], [1, 0, 0], [1, 1, 0], [2, 1, 0]]:
        mesh.node.add_node(point)
    mesh.element_dict["triangle"] = ElementMat(nb_node_per_element=3)
    for element in [[0, 1, 2], [1, 2, 3], [2, 3, 4]]:
        mesh.add_element(element, "triangle")
    mesh.element_dict["triangle"].indice = np.array([11, 12, 13])
    solution = SolutionMat(
        field=np.array([[1, 2, 3], [2, 3, 4], [2, 3, 4], [2, 3, 4], [2, 3, 4]]),
        axis_name=["time", "indice"],
        axis_size=[5, 3],
        indice=np.array([11, 12, 13]),
        type_element="triangle",
        label="B",
    )
    return MeshSolution(mesh=mesh, solution_dict={"B": solution})


def test_plot_contour_animated_without_path():
    """An animation is saved as a gif: its path is needed."""
    with pytest.raises(ValueError, match="give its save_path"):
        _mesh_solution().plot_contour(is_animated=True, is_show_fig=False)


@pytest.mark.parametrize(
    "title, win_title, expected",
    [("Flux", None, "Flux"), ("", None, ""), ("", "B", "B")],
)
def test_plot_contour_titles(monkeypatch, title, win_title, expected):
    """The title names the window when it has no title (it had none)."""

    class Configured(Exception):
        """Raised once the plotter is configured."""

    def configure_plot(pv_plotter=None, win_title="", off_screen=False):
        raise Configured(win_title)

    monkeypatch.setattr(pv_plotter_pyleecan, "configure_plot", configure_plot)
    with pytest.raises(Configured) as error:
        _mesh_solution().plot_contour(
            title=title, win_title=win_title, is_show_fig=False
        )
    assert error.value.args[0] == expected


def test_plot_contour_notebook():
    """A contour not shown: its plotter without window, returned, and its interactive scene in HTML for a notebook."""
    from pyleecan.interfaces.pyvista.pv_plotter_pyleecan import pv_plotter_pyleecan

    plotter = _mesh_solution().plot_contour(is_show_fig=False)
    assert plotter.off_screen
    html = pv_plotter_pyleecan.to_html(plotter)
    assert html.lstrip().lower().startswith("<!doctype html") or "<html" in html.lower()


def test_plot_shown_follows_pyvista():
    """A plot to show keeps the default of PyVista: no window in the tests (PYVISTA_OFF_SCREEN of the conftest).

    An explicit off_screen=False opened the windows of the animations, waiting for the user ("press Q").
    """
    from pyleecan.interfaces.pyvista.pv_plotter_pyleecan import pv_plotter_pyleecan

    plotter, _ = pv_plotter_pyleecan.configure_plot(None, "shown")
    assert plotter.off_screen
