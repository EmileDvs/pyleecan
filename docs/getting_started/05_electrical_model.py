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
    # Compute the voltages and the torque with the electrical model

    The electrical model gives the voltages, currents and torque of an operating point from an **electrical equivalent
    circuit**: `EEC_PMSM` for the synchronous machines with magnets (R. De Doncker, D. W. J. Pulle and A. Veltman,
    *Advanced Electrical Drives: Analysis, Modeling, Control*, Springer).

    ```
             <---                               --->
     -----R-----wsLqIq----              -----R-----wsLdId----
    |                     |            |                     |
    |                     |            |                    BEMF
    |                     |            |                     |
     ---------Id----------              ---------Iq----------
             --->                               --->
              Ud                                 Uq
    ```

    Its parameters come from a magnetic model (`fluxlink`): FEMM computes the flux linkages of the windings in open
    circuit (the flux of the magnets) and at the operating point (the inductances `Ld`, `Lq`); the resistance comes from
    the winding. The torque is the power without the Joule losses over the speed,
    $T_{em} = (P - R I^2) / \Omega$, with $P = q_s \Re(V I^*)$ (rms values).

    The **Toyota Prius** at one operating point, then at the 13 current angles of Yang et al. 2013 (as in
    `04_operating_points.py`, with the torque of the circuit instead of the one of FEMM). Run it from the terminal with
    `uv run --group notebook marimo edit docs/getting_started/05_electrical_model.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan.definitions import dict_2D
    from pyleecan.electrical import EEC_PMSM, Electrical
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
        EEC_PMSM,
        Electrical,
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

    The electrical model alone (no magnetic model of the simulation): its circuit computes its parameters with FEMM,
    then the voltages and the torque. The input is the current (`InputCurrent`); with a voltage instead
    (`InputVoltage`), the circuit gives the current.
    """)
    return


@app.cell
def _(
    EEC_PMSM,
    Electrical,
    InputCurrent,
    MagFEMM,
    OPdq,
    Reference,
    UseCaseSimu,
    cpu_count,
    np,
):
    # Operating point: 2000 rpm, 250 A peak at the angle of the maximum torque per ampere
    I0 = 250 / np.sqrt(2)  # Amplitude of the current [Arms]
    operating_point = OPdq(N0=2000)
    operating_point.set_I0_Phi0(I0=I0, Phi0=140 * np.pi / 180)

    # Electrical model: the circuit of the PMSM, its flux linkages computed by FEMM (magnets at 60 degC)
    electrical_model = Electrical(
        eec=EEC_PMSM(
            fluxlink=MagFEMM(is_periodicity_a=True, is_periodicity_t=True, T_mag=60),
            type_skin_effect=0,
        )
    )

    use_case_op = UseCaseSimu(
        name="Prius_electrical",
        machines=["Toyota_Prius"],
        input=InputCurrent(OP=operating_point, Nt_tot=50, Na_tot=2048),
        elec=electrical_model,
        nb_worker=cpu_count(),
        results={
            "Ud": "elec.OP.Ud_ref",
            "Uq": "elec.OP.Uq_ref",
            "Tem_av": "elec.Tem_av",
        },
        # Voltages and torque: a v2 run with FEMM 5.0 (non-regression)
        references=[
            Reference(name=name, value=value, rtol=0.02, source="v2 run, FEMM 5.0")
            for name, value in (("Ud", -201.4), ("Uq", -12.95), ("Tem_av", 353.5))
        ],
    )
    return I0, electrical_model, use_case_op


@app.cell
def _(mo):
    # Button running the operating point
    run_op = mo.ui.run_button(label="Run the operating point")
    run_op
    return (run_op,)


@app.cell
def _(mo, run_op, use_case_op):
    # Wait for the button, then compute the circuit and solve it
    mo.stop(not run_op.value, mo.md("Press **Run the operating point**."))
    result_op = use_case_op()
    out_op = result_op.get_output()
    eec = out_op.elec.eec
    mo.md(f"""
    Voltages: **Ud = {result_op.values["Ud"]:.1f} V, Uq = {result_op.values["Uq"]:.1f} V** (rms); torque of the circuit
    **{result_op.values["Tem_av"]:.1f} N.m**. Parameters of the circuit (`output.elec.eec`): Ld = {1e3 * eec.Ld:.3f} mH,
    Lq = {1e3 * eec.Lq:.3f} mH, R1 = {1e3 * eec.R1:.2f} mOhm, flux of the magnets {1e3 * eec.Phid_mag:.1f} mWb.
    """)
    return (out_op,)


@app.cell
def _(dict_2D, figure, out_op):
    # Plot the currents of the phases
    figure(out_op.elec.get_Is(output=out_op).plot_2D_Data, "time", "phase[]", **dict_2D)
    return


@app.cell
def _(dict_2D, figure, out_op):
    # Plot the voltages of the phases
    figure(out_op.elec.get_Us(output=out_op).plot_2D_Data, "time", "phase[]", **dict_2D)
    return


@app.cell
def test_electrical_point(use_case_op):
    # Run the operating point and check its voltages and torque
    use_case_op().check()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Several operating points

    The 13 current angles of Yang et al. at 250 A peak and 2000 rpm in a multi-simulation (see
    `04_operating_points.py`), the torque of the circuit kept by a data keeper (`output.elec.Tem_av`).
    """)
    return


@app.cell
def _(DataKeeper, I0, OPMatrix, OPdq, np):
    # Torque measured by Yang et al. at the current angles from 60 to 180 degrees [N.m]
    Tem_yang = np.array([79, 125, 160, 192, 237, 281, 319, 343, 353, 332, 266, 164, 22])
    Phi0_yang = (
        np.linspace(60, 180, Tem_yang.size) * np.pi / 180
    )  # Current angles [rad]

    # Define the matrix of operating points: speed, amplitude, angle
    op_matrix = OPMatrix()
    op_matrix.set_OP_array(
        np.column_stack(
            [np.full(Tem_yang.size, 2000.0), np.full(Tem_yang.size, I0), Phi0_yang]
        ),
        "N0",
        "I0",
        "Phi0",
    )

    # Operating point of the reference simulation: the first row of the matrix
    first_point = OPdq(N0=2000)
    first_point.set_I0_Phi0(I0=I0, Phi0=Phi0_yang[0])

    # Keep the angle of the current and the torque of the circuit of each simulation
    keepers = [
        DataKeeper(
            name="Stator current phase",
            symbol="Phi0",
            unit="rad",
            keeper="lambda output: output.elec.OP.get_I0_Phi0()['Phi0']",
        ),
        DataKeeper(
            name="Torque of the equivalent circuit",
            symbol="Tem_av_eec",
            unit="N.m",
            keeper="lambda output: output.elec.Tem_av",
        ),
    ]
    return Phi0_yang, Tem_yang, first_point, keepers, op_matrix


@app.cell
def _(
    InputCurrent,
    Reference,
    Tem_yang,
    UseCaseSimu,
    VarLoadCurrent,
    cpu_count,
    electrical_model,
    first_point,
    keepers,
    op_matrix,
):
    use_case_sweep = UseCaseSimu(
        name="Prius_electrical_angles",
        machines=["Toyota_Prius"],
        input=InputCurrent(OP=first_point, Nt_tot=50, Na_tot=2048),
        elec=electrical_model,
        var_simu=VarLoadCurrent(OP_matrix=op_matrix, datakeeper_list=keepers),
        nb_worker=1,  # One process: the flux linkages of parallel workers share their FEMM files (backlog)
        results={"Tem_av": "xoutput_dict.Tem_av_eec.result"},
        # The torque of the circuit within 25 N.m of the measures (7 % of the peak torque)
        references=[
            Reference(
                name="Tem_av",
                value=Tem_yang,
                rtol=0,
                atol=25,
                source="Yang et al., IEMDC 2013",
            )
        ],
    )
    return (use_case_sweep,)


@app.cell
def _(mo):
    # Button running the 13 operating points
    run_sweep = mo.ui.run_button(label="Run the 13 operating points")
    run_sweep
    return (run_sweep,)


@app.cell
def _(mo, run_sweep, use_case_sweep):
    # Wait for the button, then run the multi-simulation
    mo.stop(not run_sweep.value, mo.md("Press **Run the 13 operating points**."))
    result_sweep = use_case_sweep()
    return (result_sweep,)


@app.cell
def _(Phi0_yang, Tem_yang, dict_2D, np, plt, result_sweep):
    from pyleecan.scidatatool.plot.plot_2d import plot_2D

    # Compare the torque of the circuit with the measures of Yang et al.
    fig_yang, ax_yang = plt.subplots()
    plot_2D(
        [Phi0_yang * 180 / np.pi],
        [result_sweep.values["Tem_av"], Tem_yang],
        legend_list=["Pyleecan (equivalent circuit)", "Yang et al. 2013"],
        xlabel="Current angle [deg]",
        ylabel="Torque [N.m]",
        title="Torque of the circuit against the current angle",
        fig=fig_yang,
        ax=ax_yang,
        is_show_fig=False,
        **dict_2D,
    )
    fig_yang
    return


@app.cell
def test_torque_of_yang(use_case_sweep):
    # Run the 13 operating points and compare the torque of the circuit with the publication
    use_case_sweep().check()
    return


if __name__ == "__main__":
    app.run()
