"""Interface of pyleecan with PyVista."""

from typing import Any

import numpy as np

from pyleecan._core.optional_module import missing_module

try:
    import pyvista as pv
    import pyvista.plotting  # Loaded on demand
except ImportError as error:
    raise missing_module("pyvista", "mesh") from error

from pyleecan.definitions import config_dict

FONT_FAMILY_PYVISTA = config_dict["PLOT"]["FONT_FAMILY_PYVISTA"]
"""Font of the PyVista plots (read at the import)"""


COLOR_MAP = config_dict["PLOT"]["COLOR_DICT"]["COLOR_MAP"]
"""Colormap of the PyVista plots (read at the import)"""


class pv_plotter_pyleecan:
    """Plots of pyleecan with PyVista: the PyVista functions of pyleecan.

    Static methods (configure_plot creates the plotter).
    """

    @staticmethod
    def configure_plot(
        pv_plotter: Any,
        win_title: str,
        is_show_axes: bool = True,
        off_screen: bool = False,
    ) -> tuple[Any, dict[str, Any]]:
        """Configure a pyvista plot. If the plotter doesn't exist, create one depending on available package: PyVista or PyVistaQt.

        Parameters
        ----------
        pv_plotter : pyvista plotter
            a pyvista plotter
        win_title : str
            title of the window
        is_show_axes : bool
            True to show the axes
        off_screen : bool
            True for a plotter without window (a plot saved, exported or shown in a notebook)

        Returns
        -------
        pv_plotter : pyvista.Plotter
            Plotter to use
        sargs : dict
            Options of the scalar bar
        """

        if pv_plotter is None:
            # Instantiate pv_plotter
            pv_plotter = pv.plotting.Plotter(
                notebook=False,
                off_screen=True
                if off_screen
                else None,  # None: the default of PyVista (PYVISTA_OFF_SCREEN)
                title=win_title,
                theme=pv.plotting.themes.DocumentTheme(),
            )

        # isometric view with z towards left
        plotter: Any = pv_plotter
        plotter.view_isometric()

        if is_show_axes:
            plotter.add_axes(
                color="k", x_color="#da3061", y_color="#0069a1", z_color="#bbcf1c"
            )
        return pv_plotter, pv_plotter_pyleecan.get_scalar_bar_args()

    @staticmethod
    def get_scalar_bar_args() -> dict[str, Any]:
        """Return the options of the scalar bar of the plots of pyleecan (scalar_bar_args of PyVista)."""
        return dict(
            interactive=True,
            title_font_size=12,
            label_font_size=10,
            font_family=FONT_FAMILY_PYVISTA,
            color="black",
        )

    @staticmethod
    def plot_glyph_pv(
        pv_plotter: Any,
        mesh_pv: pv.UnstructuredGrid,
        vect_field: np.ndarray,
        is_point_arrow: bool,
        factor: float = 1,
        phase: complex = 1,
    ) -> None:
        """Plot a vector field as arrow (or glyph) using pyvista plotter.

        Parameters
        ----------
        pv_plotter : pyvista.Plotter
            a pyvista plotting object
        mesh_pv : UnstructuredGrid
            a pyvista mesh object
        vect_field : ndaray
            field to plot
        is_point_arrow : bool
            True to plot arrows on the nodes
        factor : float
            amplitude factor for vector field
        phase : complex
            coefficient to change the phase of the plot
        """

        field = np.real(vect_field * factor * phase)
        is_nodal_sol = field.shape[0] == mesh_pv.n_points

        # Add field to mesh
        if is_nodal_sol:
            mesh_pv.point_data["field_to_plot"] = field
            mesh_pv.set_active_vectors("field_to_plot", "point")
            if is_point_arrow:
                arrows_plt = mesh_pv.arrows
            else:
                # Convert point_data to cell data
                mesh_cell = mesh_pv.point_data_to_cell_data()
                surf = mesh_cell.extract_surface(
                    algorithm="geometry", pass_pointid=False, pass_cellid=False
                )
                centers2 = surf.cell_centers()
                centers2.point_data["field_to_plot"] = surf.cell_data["field_to_plot"]
                centers2.set_active_vectors("field_to_plot", "point")
                arrows_plt = centers2.arrows

        else:
            mesh_pv.cell_data["field_to_plot"] = field
            mesh_pv.active_vectors_name = "field_to_plot"
            if is_point_arrow:
                mesh_node = mesh_pv.cell_data_to_point_data()
                mesh_node.set_active_vectors("field_to_plot", "cell")
                arrows_plt = mesh_node.arrows

            else:
                cell_centers = mesh_pv.cell_centers()
                cell_centers.set_active_vectors("field_to_plot", "cell")
                arrows_plt = cell_centers.arrows

        pv_plotter.add_mesh(arrows_plt, color="red")

    @staticmethod
    def plot_mesh_field(
        pv_plotter: Any,
        sargs: dict,
        field_name: str,
        clim: list | None = None,
        *,
        mesh_pv: Any,
        field: np.ndarray,
        phase: complex = 1,
        colormap: str = COLOR_MAP,
    ) -> None:
        """Add a mesh colored by a field to a plotter."""
        mesh_field = mesh_pv
        mesh_field[field_name] = np.real(field * phase)

        pv_plotter.add_mesh(
            mesh_field,
            scalars=field_name,
            show_edges=False,
            cmap=colormap,
            clim=clim,
            scalar_bar_args=sargs,
        )

    @staticmethod
    def plot_surf_deflection(
        pv_plotter: Any,
        sargs: dict | None,
        surf_pv: Any,
        vect_field: np.ndarray,
        field: np.ndarray,
        field_name: str,
        clim: list | None = None,
        factor: float | None = None,
        phase: complex = 1,
    ) -> None:
        """Plot a vector field as arrow (or glyph) using pyvista plotter.

        Parameters
        ----------
        pv_plotter : pyvista.Plotter
            a pyvista plotting object
        *sargs: list of strings
            List of arguments for the scalar bar
        surf_pv : UnstructuredGrid
            a pyvista surface mesh object
        vect_field : ndaray
            field to plot
        field : ndarray
            a vector field to plot as glyph
        field_name : str
            name of the field
        clim : list
            a list of 2 elements for the limits of the colorbar
        factor : float
            amplitude factor for vector field
        phase : complex
            coefficient to change the phase of the plot
        """

        # Compute colorbar boundaries
        if clim is None:
            clim = [np.min(np.real(field)), np.max(np.real(field))]
            if (clim[1] - clim[0]) / clim[1] < 0.01:
                clim[0] = -abs(clim[1])
                clim[1] = abs(clim[1])

        # Compute deformation factor
        if factor is None:
            factor = 0.2 * np.max(np.abs(surf_pv.bounds)) / np.max(np.abs(vect_field))

        # Compute pyvista object
        # Add field to surf
        surf_pv.point_data[field_name] = np.real(vect_field * phase) * factor
        surf_pv.active_vectors_name = field_name

        # Warp by vectors
        surf_warp = surf_pv.warp_by_vector()

        # Add normal field amplitude for colormap
        surf_warp[field_name] = np.real(field * phase)

        # Plot mesh
        pv_plotter.add_mesh(
            surf_pv, color="grey", opacity=0.7, show_edges=True, edge_color="white"
        )

        # Plot deflection
        pv_plotter.add_mesh(
            surf_warp,
            scalars=field_name,
            opacity=1,
            show_edges=False,
            cmap=COLOR_MAP,
            clim=clim,
            scalar_bar_args=sargs,
        )

    @staticmethod
    def to_html(pv_plotter: Any) -> str:
        """Interactive scene of a plotter as a standalone HTML page (vtk.js), to show in a notebook.

        In a marimo notebook: ``mo.iframe(pv_plotter_pyleecan.to_html(meshsol.plot_contour(..., is_show_fig=False)))``.
        It needs trame-pyvista (extra ``mesh``).

        Parameters
        ----------
        pv_plotter : pyvista.Plotter
            Plotter of a plot of pyleecan (``plot_contour``, ``plot_mesh``... with ``is_show_fig=False``)

        Returns
        -------
        html : str
            HTML page of the scene
        """
        # Local imports: trame-pyvista registers the trame component of the plotters, an optional dependency
        import tempfile
        from pathlib import Path

        try:
            import trame_pyvista  # noqa: F401
        except ImportError as error:
            raise missing_module("trame_pyvista", "mesh") from error

        # Export the scene to a file (the only output of trame-pyvista), then read it
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scene.html"
            pv_plotter.trame.export_html(str(path))
            return path.read_text(encoding="utf-8")
