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
    # Use functions of your own in a multi-simulation

    A parameter sweep (`VarParamSweep`) changes the simulation with its setters, keeps values with its data keepers and
    runs post-processings: each of them can be a function of your own. Here the stator slot of the **Toyota Prius**
    scaled as a whole (all its dimensions by a factor), the machine and torque of each simulation saved as an image, and
    the images gathered in a GIF at the end (the extra `gif`). (A use case compares variants of values,
    `../getting_started/08_multi_simulation.py`; functions need the multi-simulation itself.)

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/multi_simulation_functions.py`.
    """)


@app.cell
def _():
    import tempfile
    from multiprocessing import cpu_count
    from pathlib import Path

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.magnetics import MagFEMM
    from pyleecan.post import PostFunction
    from pyleecan.simulation import (
        DataKeeper,
        InputCurrent,
        OPdq,
        ParamExplorerSet,
        Simu1,
        VarParamSweep,
    )

    return (
        DataKeeper,
        InputCurrent,
        MagFEMM,
        OPdq,
        ParamExplorerSet,
        Path,
        PostFunction,
        Simu1,
        VarParamSweep,
        cpu_count,
        load_machine,
        np,
        plt,
        tempfile,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The functions

    - **Setter** (`ParamExplorer.setter`): takes the simulation and a value, and changes the simulation. A string is the
      path of a field (`"simu.machine.stator.slot.W0"`); a function does anything, here scale every dimension of the
      slot.
    - **Keeper** (`DataKeeper.keeper`): takes the output and returns a value; `error_keeper` takes the simulation and
      returns the value of a simulation which failed (with `stop_if_error=False`).
    - **Post-processing** (`PostFunction.run`): takes the output; in `Simulation.postproc_list`, after each simulation,
      in `VarSimu.postproc_list`, after all of them (with the output of the multi-simulation).

    A function is not saved with the object (a string is): give its source as a string, or the path of a `.py` file
    defining it, for a simulation to save or to run in other processes.
    """)


@app.cell
def _(Path, np, plt):
    def scale_slot(simu, scale_factor):
        """Scale every dimension of the stator slot (widths, heights, radius)."""
        slot = simu.machine.stator.slot
        for name in ("W0", "W1", "W2", "H0", "H1", "H2", "R1"):
            setattr(slot, name, getattr(slot, name) * scale_factor)

    def plot_save(output):
        """Save the machine and the torque of a simulation as an image of the folder of the results."""
        fig, (ax_machine, ax_torque) = plt.subplots(1, 2, figsize=(10, 5))
        output.simu.machine.plot(fig=fig, ax=ax_machine, is_show_fig=False)
        ax_machine.axis("off")
        ax_machine.get_legend().remove()
        output.mag.Tem.plot_2D_Data("time", fig=fig, ax=ax_torque, is_show_fig=False)
        name = "ref" if output.simu.index is None else f"{output.simu.index:04d}"
        fig.suptitle(f"Simulation {name}: Tem_av = {output.mag.Tem_av:.1f} N.m")
        fig.savefig(Path(output.get_path_result()) / f"machine_{name}.png", dpi=60)
        plt.close(fig)

    def make_gif(xoutput):
        """Gather the images of the simulations in a GIF (the scale 1 is the reference: machine_ref, run once)."""
        import imageio.v3 as iio  # The extra gif

        folder = Path(xoutput.get_path_result())
        images = [iio.imread(path) for path in sorted(folder.glob("machine_*.png"))]
        iio.imwrite(folder / "machines.gif", images, duration=700, loop=0)

    # Keep the slot of each scale (no simulation run here): its surface
    def slot_surface(output):
        """Surface of a stator slot [mm2]."""
        stator = output.simu.machine.stator
        return 1e6 * stator.slot.comp_surface(lam=stator)

    scale_factors = np.array([0.8, 0.9, 1.0, 1.1])
    return make_gif, plot_save, scale_factors, scale_slot, slot_surface


@app.cell
def _(
    DataKeeper,
    InputCurrent,
    MagFEMM,
    OPdq,
    ParamExplorerSet,
    PostFunction,
    Simu1,
    VarParamSweep,
    cpu_count,
    load_machine,
    make_gif,
    np,
    plot_save,
    scale_factors,
    scale_slot,
    slot_surface,
    tempfile,
):
    # Reference simulation: the Prius under load, FEMM on 1/8 of the machine, a coarse mesh, its results in a new folder
    operating_point = OPdq(N0=2000)
    operating_point.set_I0_Phi0(I0=250 / np.sqrt(2), Phi0=140 * np.pi / 180)
    simu = Simu1(
        name="Prius_slot_scale",
        machine=load_machine("Toyota_Prius"),
        path_result=tempfile.mkdtemp(),
    )
    simu.input = InputCurrent(OP=operating_point, Nt_tot=32, Na_tot=1024)
    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        Kmesh_fineness=0.5,
        nb_worker=cpu_count(),
    )

    # Save the machine and torque after each simulation
    simu.postproc_list = [PostFunction(run=plot_save)]

    # Sweep the scale of the slot (a function as setter), keeping the torque and the slot surface
    simu.var_simu = VarParamSweep(
        paramexplorer_list=[
            ParamExplorerSet(
                name="Slot scale",
                symbol="scale",
                unit="",
                setter=scale_slot,
                value=scale_factors.tolist(),
            )
        ],
        datakeeper_list=[
            DataKeeper(
                name="Average torque",
                symbol="Tem_av",
                unit="N.m",
                keeper="lambda output: output.mag.Tem_av",
                error_keeper="lambda simu: np.nan",
            ),
            DataKeeper(
                name="Slot surface", symbol="S_slot", unit="mm2", keeper=slot_surface
            ),
        ],
        stop_if_error=False,  # A failed simulation gives the values of the error keepers
        is_reuse_femm_file=False,  # Each simulation has its machine: drawn again
        postproc_list=[PostFunction(run=make_gif)],  # After all the simulations
        nb_worker=1,  # One process: the functions of this notebook are not sent to other processes
    )
    return (simu,)


@app.cell
def _(mo):
    # Button running the sweep
    run_button = mo.ui.run_button(label="Run the sweep")
    run_button
    return (run_button,)


@app.cell
def _(mo, run_button, simu):
    # Wait for the button, then run the reference simulation and the four scales
    mo.stop(not run_button.value, mo.md("Press **Run the sweep**."))
    xoutput = simu.run()
    return (xoutput,)


@app.cell
def _(Path, mo, xoutput):
    # Show the values kept and the GIF made by the post-processing
    mo.vstack(
        [
            mo.md(
                f"""
                Slot scales {xoutput.paramexplorer_list[0].get_value()}: mean torque
                {", ".join(f"{value:.1f}" for value in xoutput["Tem_av"].result)} N.m, slot surface
                {", ".join(f"{value:.0f}" for value in xoutput["S_slot"].result)} mm2.
                """
            ),
            mo.image(src=Path(xoutput.get_path_result()) / "machines.gif", width=600),
        ]
    )


@app.cell
def test_scale_setter(Simu1, load_machine, scale_slot):
    # The setter scales the whole slot: its surface by the square of the factor
    simu_test = Simu1(name="scale", machine=load_machine("Toyota_Prius"))
    stator = simu_test.machine.stator
    surface = stator.slot.comp_surface(lam=stator)
    scale_slot(simu_test, 1.1)
    assert (
        abs(stator.slot.comp_surface(lam=stator) / surface - 1.21) < 1e-4
    )  # Surface computed numerically


if __name__ == "__main__":
    app.run()
