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
    # Set the operating points

    An operating point is a speed and a load: the stator current in the dq frame (`OPdq`: `Id`, `Iq`, or its amplitude
    `I0` and angle `Phi0`), a torque or a voltage. A simulation runs one operating point at a fixed speed
    (quasi-static); a multi-simulation (`VarLoadCurrent`) runs several, from a matrix of operating points.

    The **Toyota Prius**, first at one operating point, then at 13 current angles of 250 A peak, the torque compared
    with the one measured by Z. Yang, M. Krishnamurthy and I. P. Brown, "Electromagnetic and vibrational
    characteristic of IPM over full torque-speed range", IEMDC 2013. The conventions of the currents (rms values, the
    dq frame, the directions) are in the [reference](../reference/conventions.md).

    Run it from the terminal with `uv run --group notebook marimo edit docs/getting_started/04_operating_points.py`.
    """)


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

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
        np,
        plt,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## One operating point

    `OPdq` takes `Id` and `Iq` (rms), or `I0` and `Phi0` with `set_I0_Phi0` (`Id + j Iq = I0 exp(j Phi0)`); the
    current at 140 degrees is the maximum torque per ampere of the Prius at 250 A peak. The discretization of the input:
    `Nt_tot` time steps over `Nrev` revolutions (1 by default), `Na_tot` angles along the airgap. (The phase currents can
    also be given directly, `InputCurrent.Is`: one column per phase, one row per time step.)
    """)


@app.cell
def _(OPdq, np):
    # Define the operating point by its amplitude and angle, and read its dq currents [Arms]
    I0 = 250 / np.sqrt(2)  # Amplitude of the current [Arms]
    operating_point = OPdq(N0=2000)
    operating_point.set_I0_Phi0(I0=I0, Phi0=140 * np.pi / 180)
    operating_point.get_Id_Iq()
    return I0, operating_point


@app.cell
def _(InputCurrent, MagFEMM, UseCaseSimu, cpu_count, operating_point):
    # Magnetic model on 1/8 of the machine and half an electrical period, the magnets at 60 degC
    magnetic_model = MagFEMM(
        type_BH_stator=0,
        type_BH_rotor=0,
        is_periodicity_a=True,
        is_periodicity_t=True,
        T_mag=60,  # Temperature of the magnets in operation [degC]
    )

    use_case_op = UseCaseSimu(
        name="Prius_operating_point",
        machines=["Toyota_Prius"],
        input=InputCurrent(OP=operating_point, Nt_tot=128, Na_tot=2048),
        mag=magnetic_model,
        nb_worker=cpu_count(),
        fast={"input": {"Nt_tot": 32}},
    )
    return magnetic_model, use_case_op


@app.cell
def _(mo):
    # Choice of the fidelity and button running the operating point
    fidelity_op = mo.ui.dropdown(
        options=["fast", "full"], value="fast", label="Fidelity"
    )
    run_op = mo.ui.run_button(label="Run the operating point")
    mo.hstack([fidelity_op, run_op], justify="start")
    return fidelity_op, run_op


@app.cell
def _(fidelity_op, mo, run_op, use_case_op):
    # Wait for the button, then run FEMM
    mo.stop(
        not run_op.value,
        mo.md("Choose the fidelity and press **Run the operating point**."),
    )
    out_op = use_case_op(fidelity=fidelity_op.value).get_output()
    return (out_op,)


@app.cell
def _(dict_2D, figure, out_op):
    # Plot the airgap flux density along the airgap
    figure(out_op.mag.B.plot_2D_Data, "angle", **dict_2D)


@app.cell
def _(dict_2D, figure, out_op):
    # Plot the torque over time
    figure(out_op.mag.Tem.plot_2D_Data, "time", **dict_2D)


@app.cell
def _(dict_2D, figure, out_op):
    # Plot the currents of the three phases computed from Id and Iq
    figure(out_op.elec.get_Is(output=out_op).plot_2D_Data, "time", "phase[]", **dict_2D)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Several operating points

    A multi-simulation repeats the simulation of one operating point for each row of a matrix of operating points; the
    order of its columns is given with their names (`"N0", "Id", "Iq"` or `"N0", "I0", "Phi0"`, a column `"Tem"` for the
    reference torque of each point, kept as `Tem_av_ref`). Its output (`XOutput`) keeps values of each simulation:
    the mean torque and the currents by default, and the values of the data keepers added (here `I0` and `Phi0`).

    The 13 current angles of Yang et al. from 60 to 180 degrees at 250 A peak and 2000 rpm, their measured torque in
    the matrix:
    """)


@app.cell
def _(DataKeeper, I0, OPMatrix, OPdq, np):
    # Torque measured by Yang et al. at the current angles from 60 to 180 degrees [N.m]
    Tem_yang = np.array([79, 125, 160, 192, 237, 281, 319, 343, 353, 332, 266, 164, 22])
    Phi0_yang = (
        np.linspace(60, 180, Tem_yang.size) * np.pi / 180
    )  # Current angles [rad]

    # Define the matrix of operating points: speed, amplitude, angle, measured torque
    op_matrix = OPMatrix()
    op_matrix.set_OP_array(
        np.column_stack(
            [
                np.full(Tem_yang.size, 2000.0),
                np.full(Tem_yang.size, I0),
                Phi0_yang,
                Tem_yang,
            ]
        ),
        "N0",
        "I0",
        "Phi0",
        "Tem",
    )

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

    # Operating point of the reference simulation: the first row of the matrix
    first_point = OPdq(N0=2000)
    first_point.set_I0_Phi0(I0=I0, Phi0=Phi0_yang[0])
    return Tem_yang, first_point, keepers, op_matrix


@app.cell
def _(
    InputCurrent,
    Reference,
    Tem_yang,
    UseCaseSimu,
    VarLoadCurrent,
    cpu_count,
    first_point,
    keepers,
    magnetic_model,
    op_matrix,
):
    use_case_sweep = UseCaseSimu(
        name="Prius_current_angles",
        machines=["Toyota_Prius"],
        input=InputCurrent(OP=first_point, Nt_tot=128, Na_tot=2048),
        mag=magnetic_model,
        var_simu=VarLoadCurrent(OP_matrix=op_matrix, datakeeper_list=keepers),
        nb_worker=cpu_count(),
        results={"Tem_av": "xoutput_dict.Tem_av.result"},
        # The torque of FEMM within 25 N.m of the measures (7 % of the peak torque)
        references=[
            Reference(
                name="Tem_av",
                value=Tem_yang,
                rtol=0,
                atol=25,
                source="Yang et al., IEMDC 2013",
            )
        ],
        fast={"input": {"Nt_tot": 32}},
    )
    return (use_case_sweep,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the 13 operating points
    fidelity_sweep = mo.ui.dropdown(
        options=["fast", "full"], value="fast", label="Fidelity"
    )
    run_sweep = mo.ui.run_button(label="Run the 13 operating points")
    mo.hstack([fidelity_sweep, run_sweep], justify="start")
    return fidelity_sweep, run_sweep


@app.cell
def _(fidelity_sweep, mo, run_sweep, use_case_sweep):
    # Wait for the button, then run the multi-simulation
    mo.stop(
        not run_sweep.value,
        mo.md("Choose the fidelity and press **Run the 13 operating points**."),
    )
    xoutput = use_case_sweep(fidelity=fidelity_sweep.value).output
    sorted(xoutput.xoutput_dict)
    return (xoutput,)


@app.cell
def _(xoutput):
    # Plot the mean torque against the current angle
    fig_angle, _ax = xoutput.plot_multi("Phi0", "Tem_av", is_show_fig=False)
    fig_angle


@app.cell
def _(xoutput):
    # Plot the operating points in the dq plane
    fig_dq, _ax = xoutput.plot_multi("Id", "Iq", is_show_fig=False)
    fig_dq


@app.cell
def _(dict_2D, np, plt, xoutput):
    from pyleecan.scidatatool.plot.plot_2d import plot_2D

    # Compare the torque of FEMM with the measures of Yang et al.
    fig_yang, ax_yang = plt.subplots()
    plot_2D(
        [np.array(xoutput["Phi0"].result) * 180 / np.pi],
        [xoutput["Tem_av"].result, xoutput["Tem_av_ref"].result],
        legend_list=["Pyleecan (FEMM)", "Yang et al. 2013"],
        xlabel="Current angle [deg]",
        ylabel="Torque [N.m]",
        title="Torque against the current angle",
        fig=fig_yang,
        ax=ax_yang,
        is_show_fig=False,
        **dict_2D,
    )
    fig_yang


@app.cell
def test_torque_of_yang(use_case_sweep):
    # Run the 13 operating points at the fidelity "fast" and compare with the publication
    use_case_sweep(fidelity="fast").check()


if __name__ == "__main__":
    app.run()
