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
    # Run multi-simulations

    A simulation runs one operating point of one machine. A **multi-simulation** (`VarSimu`) runs it several times with
    changes: `VarLoadCurrent` over operating points, `VarParamSweep` over parameters (`ParamExplorer`: a setter and its
    values). Its output (`XOutput`) keeps values of each simulation (`xoutput_dict`, filled by data keepers) and, on
    request, their outputs (`output_list`).

    The two kinds combine: a parameter sweep of multi-simulations over operating points. In a use case, the operating
    points are the multi-simulation of the study (`var_simu`) and the parameters its comparison axes (`axes`), run as a
    parameter sweep around it.

    The **Toyota Prius**: its torque over the current angle, then over the opening of its stator slots, then both.
    Run it from the terminal with `uv run --group notebook marimo edit docs/getting_started/08_multi_simulation.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.definitions import dict_2D
    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import (
        DataKeeper,
        InputCurrent,
        OPdq,
        OPMatrix,
        VarLoadCurrent,
    )
    from pyleecan.use_case import Reference, UseCaseSimu

    def figure(plot, *args, **kwargs):
        """Figure of a plot method (drawn, not shown in a window)."""
        plot(*args, is_show_fig=False, **kwargs)
        return plt.gcf()

    return (
        DataKeeper,
        InputCurrent,
        MagFEMM,
        OPMatrix,
        OPdq,
        Reference,
        UseCaseSimu,
        VarLoadCurrent,
        cpu_count,
        dict_2D,
        figure,
        load_machine,
        np,
        plt,
    )


@app.cell
def _(DataKeeper, MagFEMM, OPMatrix, OPdq, load_machine, np):
    # Machine, its stator slot opening [m], and the magnetic model of every simulation
    machine = load_machine("Toyota_Prius")
    W0_ref = machine.stator.slot.W0
    magnetic_model = MagFEMM(is_periodicity_a=True, is_periodicity_t=True, T_mag=60)

    # Operating points: 250 A peak at the current angles of Yang et al. 2013 (60 to 180 deg), 2000 rpm, their torque
    I0 = 250 / np.sqrt(2)  # Amplitude of the current [Arms]
    Tem_yang = np.array([79, 125, 160, 192, 237, 281, 319, 343, 353, 332, 266, 164, 22])
    Phi0 = np.linspace(60, 180, Tem_yang.size) * np.pi / 180  # Current angles [rad]
    op_array = np.column_stack(
        [np.full(Phi0.size, 2000.0), np.full(Phi0.size, I0), Phi0, Tem_yang]
    )

    def operating_points(rows):
        """Matrix of the operating points of the rows given, and the first one (the reference simulation)."""
        op_matrix = OPMatrix()
        op_matrix.set_OP_array(op_array[rows], "N0", "I0", "Phi0", "Tem")
        first = OPdq(N0=2000)
        first.set_I0_Phi0(I0=I0, Phi0=op_array[rows][0, 2])
        return op_matrix, first

    # Keep the amplitude and angle of the current of each simulation
    keepers = [
        DataKeeper(
            name="Stator current rms amplitude",
            symbol="I0",
            unit="Arms",
            keeper="lambda output: output.elec.OP.get_I0_Phi0()['I0']",
        ),
        DataKeeper(
            name="Stator current phase",
            symbol="Phi0",
            unit="rad",
            keeper="lambda output: output.elec.OP.get_I0_Phi0()['Phi0']",
        ),
    ]
    return I0, W0_ref, keepers, machine, magnetic_model, operating_points


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Operating points

    A `VarLoadCurrent` from a matrix of operating points (see `04_operating_points.py`); `is_keep_all_output` keeps the
    output of every simulation. The reference simulation (the operating point of the input) is the first row of the
    matrix: pyleecan finds it in the list and does not compute it twice.
    """)
    return


@app.cell
def _(
    InputCurrent,
    UseCaseSimu,
    VarLoadCurrent,
    cpu_count,
    keepers,
    machine,
    magnetic_model,
    operating_points,
):
    # Define the 13 operating points, the output of each one kept
    op_matrix_all, first_point = operating_points(slice(None))
    use_case_load = UseCaseSimu(
        name="Prius_load",
        machines=[machine],
        input=InputCurrent(OP=first_point, Nt_tot=128, Na_tot=2048),
        mag=magnetic_model,
        var_simu=VarLoadCurrent(
            OP_matrix=op_matrix_all,
            datakeeper_list=keepers,
            is_keep_all_output=True,
            is_reuse_femm_file=True,
        ),
        nb_worker=cpu_count(),
        fast={"input": {"Nt_tot": 32}},
    )
    return (use_case_load,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the operating points
    fidelity_load = mo.ui.dropdown(
        options=["fast", "full"], value="fast", label="Fidelity"
    )
    run_load = mo.ui.run_button(label="Run the operating points")
    mo.hstack([fidelity_load, run_load], justify="start")
    return fidelity_load, run_load


@app.cell
def _(fidelity_load, mo, run_load, use_case_load):
    # Wait for the button, then run the multi-simulation
    mo.stop(
        not run_load.value,
        mo.md("Choose the fidelity and press **Run the operating points**."),
    )
    xout_load = use_case_load(fidelity=fidelity_load.value).output
    mo.md(f"""
    Values kept (`xoutput_dict`): {", ".join(sorted(xout_load.xoutput_dict))}. Mean torque of each simulation:
    {", ".join(f"{value:.0f}" for value in xout_load["Tem_av"].result)} N.m. The reference simulation is the
    simulation {xout_load.xoutput_ref_index} of the list (`xoutput_ref_index`).
    """)
    return (xout_load,)


@app.cell
def _(dict_2D, figure, xout_load):
    # Plot the airgap flux density of the third operating point, from its output
    output_3 = xout_load.output_list[2]
    figure(output_3.mag.B.plot_2D_Data, "angle", component_list=["radial"], **dict_2D)
    return


@app.cell
def _(xout_load):
    # Plot the mean torque against the current angle (any two values kept, against each other)
    fig_angle, _ax = xout_load.plot_multi("Phi0", "Tem_av", is_show_fig=False)
    fig_angle
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Parameters

    The opening of the stator slots from 10 % to 140 % of the one of the machine, at the operating point of the maximum
    torque per ampere (140 degrees): each value a variant of the use case, its changes of the simulation
    (`{"machine": {"stator": {"slot": {"W0": value}}}}`), the variants run as a `VarParamSweep`.
    """)
    return


@app.cell
def _(
    I0,
    InputCurrent,
    OPdq,
    Reference,
    UseCaseSimu,
    W0_ref,
    cpu_count,
    machine,
    magnetic_model,
    np,
):
    # Values of the slot opening [m], one variant each
    W0_values = np.linspace(0.1, 1.4, 8) * W0_ref
    slot_openings = {
        f"{1e3 * W0:.2f} mm": {"machine": {"stator": {"slot": {"W0": W0}}}}
        for W0 in W0_values
    }

    # Operating point of the maximum torque per ampere
    point_mtpa = OPdq(N0=2000)
    point_mtpa.set_I0_Phi0(I0=I0, Phi0=140 * np.pi / 180)

    use_case_sweep = UseCaseSimu(
        name="Prius_slot_opening",
        machines=[machine],
        input=InputCurrent(OP=point_mtpa, Nt_tot=128, Na_tot=2048),
        mag=magnetic_model,
        axes={"slot opening": slot_openings},
        nb_worker=cpu_count(),
        results={"Tem_av": "xoutput_dict.Tem_av.result"},
        # Mean torque of each slot opening: a v2 run with FEMM 5.0 (non-regression)
        references=[
            Reference(
                name="Tem_av",
                value=[345.6, 349.7, 352.0, 352.9, 354.3, 355.8, 355.4, 355.4],
                rtol=0.02,
                source="v2 run, FEMM 5.0",
                fidelity="fast",
            ),
        ],
        fast={"input": {"Nt_tot": 32}},
    )
    return W0_values, use_case_sweep


@app.cell
def _(mo):
    # Choice of the fidelity and button running the slot openings
    fidelity_sweep = mo.ui.dropdown(
        options=["fast", "full"], value="fast", label="Fidelity"
    )
    run_sweep = mo.ui.run_button(label="Run the slot openings")
    mo.hstack([fidelity_sweep, run_sweep], justify="start")
    return fidelity_sweep, run_sweep


@app.cell
def _(fidelity_sweep, mo, run_sweep, use_case_sweep):
    # Wait for the button, then run the parameter sweep
    mo.stop(
        not run_sweep.value,
        mo.md("Choose the fidelity and press **Run the slot openings**."),
    )
    result_sweep = use_case_sweep(fidelity=fidelity_sweep.value)
    return (result_sweep,)


@app.cell
def _(W0_values, np, plt, result_sweep):
    # Plot the mean torque against the slot opening, and find the largest one
    Tem_sweep = np.array(result_sweep.values["Tem_av"])
    best = int(np.argmax(Tem_sweep))
    fig_W0, ax_W0 = plt.subplots()
    ax_W0.plot(1e3 * W0_values, Tem_sweep, "o-")
    ax_W0.set_xlabel("Stator slot opening [mm]")
    ax_W0.set_ylabel("Mean torque [N.m]")
    ax_W0.set_title(
        f"Largest torque: {Tem_sweep[best]:.1f} N.m at {1e3 * W0_values[best]:.2f} mm"
    )
    fig_W0
    return


@app.cell
def _(plt, result_sweep):
    # Draw the slots of the first and last variants (the machine of each output)
    fig_slots, axes_slots = plt.subplots(1, 2, figsize=(10, 4))
    for ax_slot, _label in zip(
        axes_slots, (result_sweep.variants[0], result_sweep.variants[-1]), strict=True
    ):
        stator = result_sweep.get_output(_label).simu.machine.stator
        stator.slot.plot(fig=fig_slots, ax=ax_slot, is_show_fig=False, lam=stator)
        ax_slot.set_title(f"Slot opening {_label}")
    fig_slots
    return


@app.cell
def test_slot_opening(use_case_sweep):
    # Run the slot openings at the fidelity "fast" and check their torque
    use_case_sweep(fidelity="fast").check()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Both: the operating points of each slot opening

    The operating points as the multi-simulation of the study and the slot openings as its axis: each variant runs the
    9 first current angles. The output of the use case keeps, for each variant, the largest values of its operating
    points (`Max_Tem_av`...), and the output of each variant is the `XOutput` of its operating points.
    """)
    return


@app.cell
def _(
    InputCurrent,
    Reference,
    UseCaseSimu,
    VarLoadCurrent,
    W0_ref,
    cpu_count,
    keepers,
    machine,
    magnetic_model,
    np,
    operating_points,
):
    # Four slot openings, the nine first operating points of each
    op_matrix_9, first_9 = operating_points(slice(0, 9))
    openings_4 = {
        f"{1e3 * W0:.2f} mm": {"machine": {"stator": {"slot": {"W0": W0}}}}
        for W0 in np.linspace(0.1, 1, 4) * W0_ref
    }
    use_case_both = UseCaseSimu(
        name="Prius_slot_opening_load",
        machines=[machine],
        input=InputCurrent(OP=first_9, Nt_tot=64, Na_tot=2048),
        mag=magnetic_model,
        var_simu=VarLoadCurrent(
            OP_matrix=op_matrix_9, datakeeper_list=keepers, is_reuse_femm_file=True
        ),
        axes={"slot opening": openings_4},
        nb_worker=cpu_count(),
        results={"Max_Tem_av": "xoutput_dict.Max_Tem_av.result"},
        # Largest mean torque of each slot opening: a v2 run with FEMM 5.0 (non-regression)
        references=[
            Reference(
                name="Max_Tem_av",
                value=[345.6, 351.1, 355.4, 354.8],
                rtol=0.02,
                source="v2 run, FEMM 5.0",
                fidelity="fast",
            ),
        ],
        fast={"input": {"Nt_tot": 32}},
    )
    return (use_case_both,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running both layers
    fidelity_both = mo.ui.dropdown(
        options=["fast", "full"], value="fast", label="Fidelity"
    )
    run_both = mo.ui.run_button(label="Run the operating points of each slot opening")
    mo.hstack([fidelity_both, run_both], justify="start")
    return fidelity_both, run_both


@app.cell
def _(fidelity_both, mo, run_both, use_case_both):
    # Wait for the button, then run the slot openings, each one over its operating points
    mo.stop(
        not run_both.value,
        mo.md(
            "Choose the fidelity and press **Run the operating points of each slot opening**."
        ),
    )
    result_both = use_case_both(fidelity=fidelity_both.value)
    mo.md(f"""
    Values kept for each slot opening: {", ".join(sorted(result_both.output.xoutput_dict))}; the largest mean torque of
    each one: {", ".join(f"{value:.1f}" for value in result_both.values["Max_Tem_av"])} N.m.
    """)
    return (result_both,)


@app.cell
def _(plt, result_both):
    # Plot the mean torque against the current angle for each slot opening (the XOutput of each variant)
    fig_both, ax_both = plt.subplots()
    for _label in result_both.variants:
        xout_variant = result_both.get_output(_label)
        ax_both.plot(
            [value * 180 / 3.141592653589793 for value in xout_variant["Phi0"].result],
            xout_variant["Tem_av"].result,
            "o-",
            label=_label,
        )
    ax_both.set_xlabel("Current angle [deg]")
    ax_both.set_ylabel("Mean torque [N.m]")
    ax_both.legend(title="Slot opening")
    fig_both
    return


@app.cell
def test_slot_opening_and_load(use_case_both):
    # Run the slot openings over their operating points at the fidelity "fast" and check the largest torques
    use_case_both(fidelity="fast").check()
    return


if __name__ == "__main__":
    app.run()
