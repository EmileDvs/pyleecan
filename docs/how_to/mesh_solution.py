import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Use mesh solutions

    A mesh solution (`MeshSolution`) holds a mesh and the fields computed on it: the fields of FEMM (flux density, field,
    permeability...), from which the losses are computed. It plots them, gives them on a part of the mesh (a group), and
    gives their values at given axes, as the data objects (`data_slices.py`). It is built by the models; this notebook
    builds one by hand to show its parts, then uses the one of a FEMM simulation.

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/mesh_solution.py`. The plots are
    interactive scenes of PyVista (the extra `mesh`).
    """)


@app.cell
def _(mo):
    import numpy as np

    from pyleecan.interfaces.pyvista.pv_plotter_pyleecan import pv_plotter_pyleecan
    from pyleecan.mesh import (
        ElementMat,
        MeshMat,
        MeshSolution,
        NodeMat,
        RefTriangle3,
        SolutionMat,
    )

    def scene(plotter, height="400px"):
        """Interactive scene of a PyVista plot of pyleecan (made with is_show_fig=False)."""
        return mo.iframe(pv_plotter_pyleecan.to_html(plotter), height=height)

    return (
        ElementMat,
        MeshMat,
        MeshSolution,
        NodeMat,
        RefTriangle3,
        SolutionMat,
        np,
        scene,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## A mesh

    `MeshMat` stores the mesh as matrices (the coordinates of the nodes, the connectivity of the elements by type, their reference element),
    for the computations; `MeshVTK` stores it as a PyVista object, for the plots; each converts to the other. The nodes
    (`NodeMat`) are added once each (`add_node` skips a node which exists), the elements (`ElementMat`, one per type of
    element in `element_dict`) by the indices of their nodes. A trapeze of three triangles:
    """)


@app.cell
def _(ElementMat, MeshMat, NodeMat, RefTriangle3):
    # Define the nodes of the trapeze (a 3D mesh)
    mesh = MeshMat(dimension=3)
    mesh.node = NodeMat()
    for coordinate in ([0, 0, 0], [0, 1, 0], [1, 0, 0], [1, 1, 0], [2, 1, 0]):
        mesh.node.add_node(coordinate)

    # Define its three triangles by the indices of their nodes
    # (the reference triangle: its shape functions, for the areas and interpolations)
    mesh.element_dict["triangle"] = ElementMat(
        nb_node_per_element=3, ref_element=RefTriangle3()
    )
    for nodes in ([0, 1, 2], [1, 2, 3], [2, 3, 4]):
        mesh.add_element(nodes, "triangle")
    mesh.node.coordinate, mesh.element_dict["triangle"].connectivity
    return (mesh,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The mesh solution holds the mesh and its groups: names of parts of the mesh (`"stator core"`...), each the indices
    of its elements. `get_group` gives the mesh solution of a group (its mesh and fields restricted to it).
    """)


@app.cell
def _(MeshSolution, mesh, scene):
    # Define the mesh solution and a group of the two first triangles, and plot the group
    mesh_solution = MeshSolution(mesh=mesh, group={"square": [0, 1]})
    scene(mesh_solution.get_group("square").plot_mesh(is_show_fig=False))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## A field on the mesh

    A field is a solution: `SolutionMat` (an array with the names and sizes of its axes), `SolutionData` (a data object of
    SciDataTool) or `SolutionVector` (a vector field), on the nodes (`type_element="node"`) or on the elements of a type
    (`"triangle"`), each value at the index of its node or element.
    """)


@app.cell
def _(MeshSolution, SolutionMat, mesh, np, scene):
    # Define a field on the nodes (one time step), and plot it
    on_nodes = MeshSolution(mesh=mesh)
    on_nodes.add_solution(
        SolutionMat(
            label="my_field",
            type_element="node",
            field=np.array([[10, 11, 12, 13, 14]]),
            indice=[0, 1, 2, 3, 4],
            axis_name=["time", "indice"],
            axis_size=[1, 5],
        )
    )
    scene(on_nodes.plot_contour(is_show_fig=False))


@app.cell
def _(MeshSolution, SolutionMat, mesh, np, scene):
    # Define a field on the triangles (one value each), and plot it
    on_elements = MeshSolution(mesh=mesh)
    on_elements.add_solution(
        SolutionMat(
            label="my_field",
            type_element="triangle",
            field=np.array([[10, 11, 12]]),
            indice=[0, 1, 2],
            axis_name=["time", "indice"],
            axis_size=[1, 3],
        )
    )
    scene(on_elements.plot_contour(is_show_fig=False))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## A mesh of a file

    `ImportMeshMat` reads a mesh of a file (`.unv`; the other formats through meshio): a 3D mesh of hexahedra and
    tetrahedra of the tests of pyleecan.
    """)


@app.cell
def _(MeshSolution, mo, scene):
    from pyleecan.import_data import ImportMeshMat

    # Read the mesh of a file of the repository, and plot it
    path_unv = (
        mo.notebook_dir().parents[1] / "tests" / "data" / "mesh" / "mesh_test_mixte.unv"
    )
    mesh_file = ImportMeshMat(file_path=str(path_unv)).get_data()
    scene(MeshSolution(mesh=mesh_file).plot_mesh(is_show_fig=False))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The mesh solution of FEMM

    `MagFEMM` keeps its mesh and fields (`is_get_meshsolution=True`, the fields of `solution_list`): in the stator frame
    (`B_S`, on the elements of the stator) and in the rotor frame (`B_R`), merged by `OutMag.get_meshsolution` (`B` on
    all the elements). An SPMSM under load, 4 time steps:
    """)


@app.cell
def _():
    from multiprocessing import cpu_count

    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import InputCurrent, OPdq
    from pyleecan.use_case import UseCaseSimu

    use_case = UseCaseSimu(
        name="SPMSM_mesh_solution",
        machines=["SPMSM_003"],
        input=InputCurrent(
            OP=OPdq(N0=3000, Id_ref=0, Iq_ref=-184), Nt_tot=4, Na_tot=1024
        ),
        # Linear laminations, the half of the machine, every time step, the mesh solution of B, H and mu kept
        mag=MagFEMM(
            type_BH_stator=1,
            type_BH_rotor=1,
            is_periodicity_a=True,
            is_periodicity_t=False,
            is_get_meshsolution=True,
            solution_list=["B", "H", r"\mu"],
        ),
        nb_worker=cpu_count(),
    )
    return (use_case,)


@app.cell
def _(mo):
    # Button running FEMM
    run_button = mo.ui.run_button(label="Run FEMM")
    run_button
    return (run_button,)


@app.cell
def _(mo, run_button, use_case):
    # Wait for the button, then run FEMM and merge the fields of both frames
    mo.stop(not run_button.value, mo.md("Press **Run FEMM**."))
    femm_solution = use_case().get_output().mag.get_meshsolution()
    mo.md(f"""
    Groups of the mesh: {", ".join(sorted(femm_solution.group))}; fields: {", ".join(femm_solution.keys())};
    {femm_solution.mesh.node.nb_node} nodes, {femm_solution.mesh.element_dict["triangle"].nb_element} triangles.
    """)
    return (femm_solution,)


@app.cell
def _(femm_solution, scene):
    # Plot the mesh of the stator core and of the rotor core
    scene(
        femm_solution.get_group(["stator core", "rotor core"]).plot_mesh(
            is_show_fig=False
        )
    )


@app.cell
def _(femm_solution, scene):
    # Plot the flux density on the whole mesh (its first field), its colors between 0 and 2 T
    scene(femm_solution.plot_contour(label="B", clim=[0, 2], is_show_fig=False))


@app.cell
def _(femm_solution, scene):
    # Plot the magnetic field on the stator core and winding at the third time step
    stator = femm_solution.get_group(["stator core", "stator winding"])
    scene(stator.plot_contour("time[2]", label="H", clim=[0, 2e5], is_show_fig=False))


@app.cell
def _(femm_solution, scene):
    # Plot the magnetic field of the stator core as arrows
    scene(
        femm_solution.get_group("stator core").plot_glyph(
            label="H", factor=5e-3, is_show_fig=False
        )
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The interface between groups: the group names before `"/"` against the ones after it (the lines of the stator core
    against the airgap and the winding):
    """)


@app.cell
def _(femm_solution, scene):
    # Plot the interface of the stator core with the airgap and the winding
    scene(
        femm_solution.get_group(
            ["stator core", "/", "airgap", "stator winding"]
        ).plot_mesh(is_show_fig=False)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Extract and compute

    `get_field` gives the values of a field at the axes asked, as the data objects (`"time[0]"`, `"indice"`,
    `"component"`...). The B(H) of the magnets, from their mesh solution:
    """)


@app.cell
def _(femm_solution, np):
    import matplotlib.pyplot as plt

    # Read B and H on the magnets at every time step (time, element, component)
    magnets = femm_solution.get_group("rotor magnets")
    B_magnets = magnets.get_field("time", "indice", "component", label="B")
    H_magnets = magnets.get_field("time", "indice", "component", label="H")

    # Plot the amplitudes of B against H in every element of the magnets
    fig_BH, ax_BH = plt.subplots()
    ax_BH.scatter(
        np.linalg.norm(H_magnets, axis=-1).ravel(),
        np.linalg.norm(B_magnets, axis=-1).ravel(),
        s=2,
    )
    ax_BH.set_xlabel("|H| [A/m]")
    ax_BH.set_ylabel("|B| [T]")
    ax_BH.set_title("Flux density and field in the magnets")
    fig_BH


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A field computed from the others is added to the mesh solution as a new solution: the magnetic energy density
    $w = B \cdot H / 2$ on the stator core.
    """)


@app.cell
def _(SolutionMat, femm_solution, np, scene):
    # Compute the energy density on the elements of the stator core [J/m3]
    stator_core = femm_solution.get_group("stator core")
    B_core = stator_core.get_field("time", "indice", "component", label="B")
    H_core = stator_core.get_field("time", "indice", "component", label="H")
    w_mag = np.sum(B_core * H_core, axis=-1) / 2
    indices = stator_core.mesh.element_dict["triangle"].indice

    # Add it as a solution of the elements, and plot it
    stator_core.add_solution(
        SolutionMat(
            label="w_mag",
            type_element="triangle",
            field=w_mag,
            indice=indices,
            axis_name=["time", "indice"],
            axis_size=list(w_mag.shape),
        )
    )
    scene(stator_core.plot_contour(label="w_mag", is_show_fig=False))


@app.cell
def test_mesh_solution(MeshSolution, SolutionMat, mesh, np):
    # The trapeze: three triangles of area 1/2, two in the group, a field on the nodes read back
    assert np.isclose(mesh.get_element_area().sum(), 1.5)
    mesh_test = MeshSolution(mesh=mesh, group={"square": [0, 1]})
    assert mesh_test.get_group("square").mesh.element_dict["triangle"].nb_element == 2
    mesh_test.add_solution(
        SolutionMat(
            label="f",
            type_element="node",
            field=np.array([[10, 11, 12, 13, 14]]),
            indice=[0, 1, 2, 3, 4],
            axis_name=["time", "indice"],
            axis_size=[1, 5],
        )
    )
    assert np.array_equal(
        mesh_test.get_field("indice", label="f"), [10, 11, 12, 13, 14]
    )


@app.cell
def test_femm_mesh_solution(use_case):
    # The mesh femm_test of FEMM: B and H on every element of the stator core, 4 time steps, 2 components
    femm_test = use_case().get_output().mag.get_meshsolution()
    core_test = femm_test.get_group("stator core")
    nb_element = core_test.mesh.element_dict["triangle"].nb_element
    assert core_test.get_field("time", "indice", "component", label="B").shape == (
        4,
        nb_element,
        2,
    )
    assert {"stator core", "rotor magnets", "airgap"} <= set(femm_test.group)


if __name__ == "__main__":
    app.run()
