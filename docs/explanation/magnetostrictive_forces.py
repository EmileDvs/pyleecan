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
    # Magnetostrictive forces

    The deformation of a ferromagnetic material comes from the magnetic forces and from magnetostriction. `ForceTensor`
    computes the nodal forces equivalent to magnetostriction on the mesh of the magnetic model, with the tensor of an
    isotropic material of L. Vandevelde, J. Gyselinck, M. A. C. De Wulf and J. A. A. Melkebeek, "Finite-element
    computation of the deformation of ferromagnetic material taking into account magnetic forces and
    magnetostriction", IEEE Trans. Magn. 40(2), 2004:

    $$T = -\alpha_1 \mu_0 M M^T - \alpha_2 \mu_0 |M|^2 I, \qquad M = B / \mu_0 - H$$

    with $\alpha_1$, $\alpha_2$ polynomials of $(\mu_0 |M|)^2$ fitted on the magnetostriction of the material (the
    coefficients of the article by default). The forces are the divergence of the tensor, $f = \nabla \cdot T$ (as for
    the Maxwell tensor; see the [conventions](../reference/conventions.md)), computed on each triangle of the mesh by
    the flux of the tensor through its edges, half on each node of an edge.

    The stator of the **Benchmark machine** (12 slots, 10 poles) at no load, linear laminations, compared with the
    forces computed by L. Vandevelde (Ghent University) on another mesh of the same stator.

    Run it from the terminal with `uv run --group notebook marimo edit docs/explanation/magnetostrictive_forces.py`.
    """)
    return


@app.cell
def _(mo):
    import csv
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.force import ForceTensor
    from pyleecan.interfaces.pyvista.pv_plotter_pyleecan import pv_plotter_pyleecan
    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import InputCurrent, OPdq
    from pyleecan.use_case import UseCaseSimu

    def scene(plotter, height="450px"):
        """Interactive scene of a PyVista plot of pyleecan (made with is_show_fig=False)."""
        return mo.iframe(pv_plotter_pyleecan.to_html(plotter), height=height)

    return (
        ForceTensor,
        InputCurrent,
        MagFEMM,
        OPdq,
        UseCaseSimu,
        cpu_count,
        csv,
        load_machine,
        np,
        plt,
        scene,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The simulation

    FEMM gives B, H and the permeability of the elements (`solution_list`, `is_get_meshsolution=True`), on the whole
    machine; `ForceTensor` computes the nodal forces of its group (the stator core), with the tensors of its `tensor`
    dictionary (here magnetostriction only). The rotor is where it was for the forces of the reference: half a pole
    pitch after the initial angle of pyleecan (`angle_rotor_initial`).
    """)
    return


@app.cell
def _(
    ForceTensor, InputCurrent, MagFEMM, OPdq, UseCaseSimu, cpu_count, load_machine, np
):
    # Rotor position of the reference: half a pole pitch after the initial angle [rad]
    machine = load_machine("Benchmark")
    angle_rotor = machine.comp_angle_rotor_initial() + np.pi / (
        2 * machine.get_pole_pair_number()
    )

    use_case = UseCaseSimu(
        name="Benchmark_magnetostriction",
        machines=[machine],
        input=InputCurrent(
            OP=OPdq(N0=1200, Id_ref=0, Iq_ref=0),
            Ir=None,
            Na_tot=2**6,
            Nt_tot=1,
            angle_rotor_initial=angle_rotor,
        ),
        # Linear laminations, the whole machine, B, H and mu of the elements kept
        mag=MagFEMM(
            type_BH_stator=1,
            type_BH_rotor=1,
            is_periodicity_a=False,
            is_periodicity_t=False,
            is_get_meshsolution=True,
            solution_list=["B", "H", r"\mu"],
            is_sliding_band=False,
        ),
        force=ForceTensor(
            is_periodicity_a=False,
            is_periodicity_t=False,
            tensor={"magnetostriction": True},
        ),
        nb_worker=cpu_count(),
    )
    return machine, use_case


@app.cell
def _(mo):
    # Button running FEMM and the force model
    run_button = mo.ui.run_button(label="Run FEMM and the forces")
    run_button
    return (run_button,)


@app.cell
def _(mo, run_button, use_case):
    # Wait for the button, then run the simulation
    mo.stop(not run_button.value, mo.md("Press **Run FEMM and the forces**."))
    out = use_case().get_output()
    return (out,)


@app.cell
def _(out, scene):
    # Plot the nodal forces of the stator as arrows
    scene(
        out.force.meshsolution.plot_glyph(
            label="F", is_point_arrow=True, is_show_fig=False
        )
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Against the reference

    The reference nodal forces (`tests/data/Benchmark_model_stator_ms.csv`: the coordinates of each node in mm and its
    force in N/mm) are on another mesh (FEMM 4.2), so the nodes differ. The sum of the nodal forces of a region is the
    traction on its boundary, independent of the mesh: the forces are compared by their resultants on the teeth of 12
    angular sectors, radial and tangential.
    """)
    return


@app.cell
def _(csv, mo, np):
    # Read the reference nodal forces: coordinates [m], forces [N/m]
    path_ref = (
        mo.notebook_dir().parents[1]
        / "tests"
        / "data"
        / "Benchmark_model_stator_ms.csv"
    )
    with open(path_ref, encoding="utf-8") as file:
        rows = list(csv.reader(file))[3:]
    xy_ref = np.array([[float(row[1]), float(row[2])] for row in rows]) * 1e-3
    force_ref = np.array([[float(row[3]), float(row[4])] for row in rows]) * 1e3

    def sector_resultants(xy, force, R_max, Nsector):
        """Radial and tangential resultants of the nodal forces below the radius R_max, in Nsector angular sectors."""
        z = xy[:, 0] + 1j * xy[:, 1]
        is_tooth = np.abs(z) < R_max
        sector = ((np.angle(z[is_tooth]) + np.pi) // (2 * np.pi / Nsector)).astype(
            int
        ) % Nsector

        # Project the force of each node on the radial and tangential directions of its sector
        angle = -np.pi + (sector + 0.5) * 2 * np.pi / Nsector
        f = (force[is_tooth, 0] + 1j * force[is_tooth, 1]) * np.exp(-1j * angle)
        return np.bincount(sector, f.real, minlength=Nsector), np.bincount(
            sector, f.imag, minlength=Nsector
        )

    return force_ref, sector_resultants, xy_ref


@app.cell
def _(force_ref, machine, mo, np, out, plt, sector_resultants, xy_ref):
    # Nodal forces of pyleecan [N/m]
    field = out.force.meshsolution.get_solution(label="F").field
    xy = out.force.meshsolution.mesh.node.coordinate
    force = np.stack(
        [field.components[c].values[0] for c in ("comp_x", "comp_y")], axis=1
    )

    # Resultants on the teeth (below 90 % of the slot height) of each of the 12 sectors
    stator = machine.stator
    R_teeth = stator.Rint + 0.9 * stator.slot.comp_height(lam=stator)  # [m]
    Zs = stator.slot.Zs
    computed = sector_resultants(xy, force, R_teeth, Zs)
    reference = sector_resultants(xy_ref, force_ref, R_teeth, Zs)

    # Plot them side by side, and the agreement of all of them
    fig_sectors, axes_sectors = plt.subplots(1, 2, figsize=(13, 4))
    for ax_sector, name, k in zip(
        axes_sectors, ("radial", "tangential"), (0, 1), strict=True
    ):
        ax_sector.bar(np.arange(Zs) - 0.2, computed[k], width=0.4, label="pyleecan")
        ax_sector.bar(np.arange(Zs) + 0.2, reference[k], width=0.4, label="Vandevelde")
        ax_sector.set_xlabel("Sector")
        ax_sector.set_ylabel(f"{name.capitalize()} resultant [N/m]")
        ax_sector.legend()
    fig_sectors.tight_layout()
    all_computed, all_reference = np.concatenate(computed), np.concatenate(reference)
    cosine = (
        all_computed
        @ all_reference
        / np.linalg.norm(all_computed)
        / np.linalg.norm(all_reference)
    )
    ratio = np.linalg.norm(all_computed) / np.linalg.norm(all_reference)
    mo.vstack(
        [
            fig_sectors,
            mo.md(
                f"Direction of the resultants against the reference: cosine **{cosine:.3f}**; size **{ratio:.2f}** "
                "times the reference (the meshes and the linear permeability of the stator differ)."
            ),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
