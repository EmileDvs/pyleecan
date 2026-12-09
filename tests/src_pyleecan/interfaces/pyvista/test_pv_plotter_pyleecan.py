"""pv_plotter_pyleecan: the plots of pyleecan with PyVista (glyphs, fields, deflection)."""

import numpy as np
import pytest

from pyleecan._core.lazy_modules import pv
from pyleecan.interfaces.pyvista.pv_plotter_pyleecan import pv_plotter_pyleecan


@pytest.fixture
def plotter():
    """Plotter without window, configured as in pyleecan."""
    pv_plotter, sargs = pv_plotter_pyleecan.configure_plot(
        pv.Plotter(off_screen=True), win_title="Test"
    )
    assert sargs == pv_plotter_pyleecan.get_scalar_bar_args()
    yield pv_plotter
    pv_plotter.close()


def square():
    """Square of two triangles in the plane z=0."""
    points = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], dtype=float)
    cells = np.array([3, 0, 1, 2, 3, 0, 2, 3])
    return pv.UnstructuredGrid(cells, [pv.CellType.TRIANGLE] * 2, points)


@pytest.mark.parametrize("is_nodal", [True, False])
@pytest.mark.parametrize("is_point_arrow", [True, False])
def test_plot_glyph_pv(plotter, is_nodal, is_point_arrow):
    """The arrows of a field on the nodes or the elements, drawn on either."""
    mesh = square()
    n_values = mesh.n_points if is_nodal else mesh.n_cells
    field = np.tile([1.0, 0.0, 0.0], (n_values, 1))
    n_actors = len(plotter.actors)
    pv_plotter_pyleecan.plot_glyph_pv(plotter, mesh, field, is_point_arrow)
    assert len(plotter.actors) == n_actors + 1
    np.testing.assert_array_equal(
        mesh.point_data["field_to_plot"]
        if is_nodal
        else mesh.cell_data["field_to_plot"],
        field,
    )


def test_plot_mesh_field(plotter):
    """The real part of the field at the phase, on the mesh."""
    mesh = square()
    field = np.array([1, 2, 3, 4]) * 1j
    pv_plotter_pyleecan.plot_mesh_field(
        plotter, {}, "B", mesh_pv=mesh, field=field, phase=-1j
    )
    np.testing.assert_array_equal(mesh["B"], [1, 2, 3, 4])


def test_plot_surf_deflection(plotter):
    """Default color limits centered for a constant field; deflection a fifth of the size."""
    surf = square()
    vect_field = np.tile([0.0, 0.0, 2.0], (4, 1))
    pv_plotter_pyleecan.plot_surf_deflection(
        plotter, None, surf, vect_field, field=np.full(4, 3.0), field_name="u"
    )
    np.testing.assert_allclose(surf.point_data["u"][:, 2], 0.2)  # 0.2 * 1 / 2 * 2
    assert len(plotter.actors) >= 2  # The surface, then its deflection
