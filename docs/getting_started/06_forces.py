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
    # Compute the magnetic forces

    The force model computes the **airgap surface force** (AGSF) with the Maxwell stress tensor (`ForceMT`), from the
    airgap flux density of the magnetic model: the simulation runs its models one after the other, each one reading the
    output of the previous one (FEMM, then the forces). The airgap surface force is the stress on the stator bore per
    unit area, radial (outward positive) and tangential (counterclockwise positive): see the
    [conventions](../reference/conventions.md), and [the airgap surface force](../explanation/airgap_surface_force.py)
    for its limits.

    The **Toyota Prius** under load. Run it from the terminal with
    `uv run --group notebook marimo edit docs/getting_started/06_forces.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan.definitions import dict_2D, dict_3D
    from pyleecan.force import ForceMT
    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import InputCurrent, OPdq
    from pyleecan.use_case import UseCaseSimu

    def figure(plot, *args, **kwargs):
        """Figure of a plot method of a field (drawn, not shown in a window)."""
        plot(*args, is_show_fig=False, **kwargs)
        return plt.gcf()

    return (
        ForceMT,
        InputCurrent,
        MagFEMM,
        OPdq,
        UseCaseSimu,
        cpu_count,
        dict_2D,
        dict_3D,
        figure,
        np,
    )


@app.cell
def _(ForceMT, InputCurrent, MagFEMM, OPdq, UseCaseSimu, cpu_count, np):
    # Operating point: 1000 rpm, 250 A peak at the angle of the maximum torque per ampere
    operating_point = OPdq(N0=1000)
    operating_point.set_I0_Phi0(I0=250 / np.sqrt(2), Phi0=140 * np.pi / 180)

    use_case = UseCaseSimu(
        name="Prius_forces",
        machines=["Toyota_Prius"],
        input=InputCurrent(OP=operating_point, Na_tot=252 * 8, Nt_tot=50 * 8),
        # FEMM, then the Maxwell stress tensor in the middle of the airgap (both on their periodicities)
        mag=MagFEMM(is_periodicity_a=True, is_periodicity_t=True),
        force=ForceMT(is_periodicity_a=True, is_periodicity_t=True),
        nb_worker=cpu_count(),
        fast={"input": {"Nt_tot": 32}},
    )
    return (use_case,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the use case
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run FEMM and the forces")
    mo.hstack([fidelity, run_button], justify="start")
    return fidelity, run_button


@app.cell
def _(fidelity, mo, run_button, use_case):
    # Wait for the button, then run the magnetic and force models
    mo.stop(
        not run_button.value,
        mo.md("Choose the fidelity and press **Run FEMM and the forces**."),
    )
    out = use_case(fidelity=fidelity.value).get_output()
    return (out,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Results

    The output of the force model (`output.force`) holds its time and angle axes, the radius where the force is
    computed (`Rag`) and the airgap surface force `AGSF` (a `VectorField`: radial and tangential components). The plot
    commands are the ones of `03_plots.py`.
    """)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot both components along the airgap at the first time step
    figure(out.force.AGSF.plot_2D_Data, "angle{°}", **dict_2D)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot their spectrum along the airgap (wavenumbers)
    figure(out.force.AGSF.plot_2D_Data, "wavenumber=[0,78]", **dict_2D)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot them over time at the 11th angle, and their spectrum over time
    figure(
        out.force.AGSF.plot_2D_Data, "time", "angle[10]", is_auto_ticks=False, **dict_2D
    )
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot their spectrum over time, below 4 kHz
    figure(
        out.force.AGSF.plot_2D_Data, "freqs=[0,4000]", is_auto_ticks=False, **dict_2D
    )
    return


@app.cell
def _(dict_3D, figure, out):
    # Plot the radial force over time and angle, from above
    figure(
        out.force.AGSF.plot_3D_Data,
        "time",
        "angle{°}",
        component_list=["radial"],
        is_2D_view=True,
        **dict_3D,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The torque from the forces

    The tangential force on a circle of the airgap gives the torque on the rotor (the reaction of the one on the
    stator): $T = -R_{ag}^2 L \int_0^{2\pi} AGSF_t \, d\theta$, with $L$ the length of the lamination. It is the torque
    of FEMM, whatever the radius of the circle (the stress tensor of the airgap).
    """)
    return


@app.cell
def _(np):
    def torque_of_forces(output):
        """Mean torque on the rotor from the tangential airgap surface force [N.m]."""
        # Tangential force over time and angle on the whole airgap [N/m2]
        result = output.force.AGSF.get_rphiz_along("time", "angle")
        AGSF_t = result["tangential"]
        angle = result["angle"]

        # Integrate it along the airgap circle (the angles evenly spaced over 2 pi), on the lamination length
        Rag = output.force.Rag
        L = output.simu.machine.rotor.L1
        torque = -(Rag**2) * L * AGSF_t.sum(axis=1) * (2 * np.pi / angle.size)
        return float(np.mean(torque))

    return (torque_of_forces,)


@app.cell
def _(mo, out, torque_of_forces):
    # Compare the torque of the forces with the torque of FEMM
    mo.md(f"""
    Torque of the forces **{torque_of_forces(out):.1f} N.m**, torque of FEMM **{out.mag.Tem_av:.1f} N.m**.
    """)
    return


@app.cell
def test_torque_of_forces(np, torque_of_forces, use_case):
    # The torque of the airgap surface force is the one of FEMM within 0.1 %
    output = use_case(fidelity="fast").get_output()
    assert np.isclose(torque_of_forces(output), output.mag.Tem_av, rtol=1e-3)
    return


if __name__ == "__main__":
    app.run()
