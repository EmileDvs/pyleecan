import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md(r"""
    # Efficiency map of a PMSM

    The efficiency and losses of the Toyota Prius in the torque-speed plane, in two use cases:

    1. **`UseCaseLUTdq`**: the look-up table of the machine, one magnetic simulation (FEMM) per (Id, Iq) of a grid
       of currents, with its mesh solutions and magnetic losses (`is_get_meshsolution`, `is_loss`).
    2. **`UseCaseMTPA`**: the operating points of the map, the MTPA at each speed and load rate, with at each point
       the Joule losses and the magnetic losses by name (`MagLUTdq`, the losses of the mesh solutions of the table
       at the currents and speed of the point).
    3. **`UseCaseEfficiencyMap`**: the input power and the efficiency of the points of the MTPA, by load rate and
       speed; at some speeds (`N0_dq`) the same quantities on a fine grid of the dq plane, without any simulation.
       The map also takes points of your own on the table instead of an MTPA: the speeds `N0` and, by load and
       speed, the torques `Tem_av_ref` or the currents `Id` and `Iq`.

    A use case is called at a fidelity: `"full"` (the settings of the study, a few minutes with FEMM) or `"fast"` (a
    coarse grid, fewer time steps and speeds, to check the workflow). Run it from the terminal with
    `uv run --group notebook marimo edit tutorials/tuto_efficiency_map.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import numpy as np

    from pyleecan import USER_DIR, load_machine
    from pyleecan.machine import MachineIPMSM
    from pyleecan.use_case import UseCaseEfficiencyMap, UseCaseLUTdq, UseCaseMTPA

    return (
        MachineIPMSM,
        USER_DIR,
        UseCaseEfficiencyMap,
        UseCaseLUTdq,
        UseCaseMTPA,
        cpu_count,
        load_machine,
        np,
    )


@app.cell
def _(mo):
    mo.md(r"""
    ## The limits of the drive

    A maximum RMS phase voltage, and a maximum current density in the stator conductors, which gives the maximum
    RMS phase current (density × conductor area of a parallel path × number of parallel paths). The settings of the
    efficiency map of "Electromagnetic Analysis and Design Methodology for Permanent Magnet Motors Using
    MotorAnalysis-PM Software" (https://www.mdpi.com/2075-1702/7/4/75).
    """)
    return


@app.cell
def _(MachineIPMSM, load_machine, mo):
    # Load the machine of the library (the class types the machine)
    machine = load_machine("Toyota_Prius", MachineIPMSM)
    winding = machine.stator.winding

    # Maximum RMS phase voltage [Vrms]
    Urms_max = 153
    # Maximum current density [A/m2]
    Jrms_max = 27e6
    # Maximum RMS phase current [Arms]
    Irms_max = Jrms_max * winding.conductor.comp_surface_active() * winding.Npcp

    mo.md(f"Urms_max = **{Urms_max} Vrms**, Irms_max = **{Irms_max:.1f} Arms**")
    return Irms_max, Urms_max


@app.cell
def _(mo):
    mo.md(r"""
    ## The use cases

    The table covers the currents of the MTPA: Id from -Irms_max to 0 (flux weakening), Iq from 0 to Irms_max
    (motor). Its mesh solutions give the magnetic losses at any speed: the loss models scale the losses of each
    element with the frequency. The table is saved in the folder of the user and loaded again on the next runs
    (`is_reuse_output`): delete the file to compute it again. `fast` holds the changes of each use case at the
    fidelity "fast".
    """)
    return


@app.cell
def _(Irms_max, USER_DIR, UseCaseLUTdq, cpu_count):
    lut_case = UseCaseLUTdq(
        name="LUT_Prius_losses",
        description="Look-up table of the Toyota Prius on a 5 x 5 grid of dq currents, with its losses (FEMM)",
        machines=["Toyota_Prius"],
        # Grid of currents: Id from -Irms_max to 0 (flux weakening), Iq from 0 to Irms_max (motor)
        Id_min=-Irms_max,
        Id_max=0,
        n_Id=5,
        Iq_min=0,
        Iq_max=Irms_max,
        n_Iq=5,
        # Time and angle steps of each FEMM simulation (the time steps set the harmonics of the core losses)
        Nt_tot=40,
        Na_tot=1600,
        # Mesh solutions and magnetic losses of each simulation, interpolated by the map
        is_get_meshsolution=True,
        is_loss=True,
        # FEMM simulations in parallel on every processor
        nb_worker=cpu_count(),
        # Coarser grid and fewer time steps at the fidelity "fast"
        fast={"n_Id": 3, "n_Iq": 3, "Nt_tot": 16},
        # Table saved in the folder of the user, loaded again on the next runs
        save_path=f"{USER_DIR}/tutorials/LUT_Prius_losses.json",
        is_reuse_output=True,
    )
    return (lut_case,)


@app.cell
def _(Irms_max, Urms_max, UseCaseMTPA, lut_case, np):
    mtpa_case = UseCaseMTPA(
        name="MTPA_Prius",
        description="MTPA of the Toyota Prius from 500 to 6000 rpm, at 7 load rates, with its losses",
        # Look-up table of the machine (computed first, or loaded)
        lut_case=lut_case,
        # Speeds [rpm] and load rates (fractions of the largest torque at each speed)
        N0=np.linspace(500, 6000, 50),
        load_rate=np.linspace(1 / 7, 1, 7),
        # Limits of the drive
        Urms_max=Urms_max,
        Irms_max=Irms_max,
        # Stator winding temperature [degC]
        Tsta=120,
        # Losses of each point: "joule" (the equivalent circuit only), "joule+stator core", or "all" the magnetic
        # losses too (on the mesh solutions of the table)
        type_loss="all",
        # Fewer speeds and load rates at the fidelity "fast"
        fast={"N0": np.linspace(500, 6000, 12), "load_rate": np.linspace(0.25, 1, 4)},
    )
    return (mtpa_case,)


@app.cell
def _(UseCaseEfficiencyMap, mtpa_case, np):
    map_case = UseCaseEfficiencyMap(
        name="Efficiency_map_Prius",
        description="Efficiency map of the Toyota Prius on the points of its MTPA",
        # Operating points of the map: the ones of the MTPA (run first, the table before it)
        mtpa_case=mtpa_case,
        # Speeds of the maps of the dq plane [rpm], on 50 x 50 currents
        N0_dq=np.array([1200.0, 5000.0]),
        n_dq=50,
    )
    return (map_case,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the use cases
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run the use cases")

    mo.hstack([fidelity, run_button], justify="start")
    return fidelity, run_button


@app.cell
def _(fidelity, map_case, mo, run_button):
    # Wait for the button
    mo.stop(
        not run_button.value,
        mo.md(
            "Choose the fidelity and press **Run the use cases** (FEMM computes the table first)."
        ),
    )

    # Run the map (the table, then the MTPA, first)
    result = map_case(fidelity=fidelity.value)

    # Values by load rate (rows) and speed (columns)
    values = result.values
    return (values,)


@app.cell
def _(mo):
    mo.md(r"""
    ## Efficiency map

    Speed on x, torque on y: each point is an operating point of the MTPA. The upper edge is the torque-speed curve
    at full load (current limit, then voltage limit above the base speed). `levels` sets the contour lines,
    `gamma` the colors (above 1, more colors for the high values).
    """)
    return


@app.cell
def _(map_case, values):
    map_case.plot_map(
        values,
        "efficiency",
        levels=[0.8, 0.85, 0.9, 0.92, 0.94, 0.95, 0.96, 0.97],
        gamma=3,
    )
    return


@app.cell
def _(mo, values):
    # Best efficiency and its operating point
    i_best = values["efficiency"].argmax()

    mo.md(
        f"Best efficiency: **{values['efficiency'].max():.1%}** at "
        f"{values['N0'].flat[i_best]:.0f} rpm, {values['Tem_av'].flat[i_best]:.0f} N.m"
    )
    return


@app.cell
def _(mo, values):
    # Choice of the loss to plot
    loss_name = mo.ui.dropdown(
        options=list(values["losses"]), value="stator joule", label="Loss"
    )

    mo.vstack(
        [
            mo.md(r"""
    ## Loss maps

    The losses by name (`values["losses"]`): the Joule losses of the stator winding at the temperature `Tsta`,
    and the magnetic losses of the loss models of the table. At low speed the Joule losses dominate; the core
    losses grow with the frequency.
    """),
            loss_name,
        ]
    )
    return (loss_name,)


@app.cell
def _(loss_name, map_case, values):
    map_case.plot_map(values, loss_name.value)
    return


@app.cell
def _(map_case, values):
    # Sum of the magnetic losses [W]
    map_case.plot_map(values, "Pmag_losses")
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Maps of the dq plane

    At the speeds `N0_dq`, the quantities of the table on a grid of currents (`ElecLUTdq.comp_dq_values`): torque,
    voltage, losses, efficiency. Only the feasible currents are shown, within the current limit and the voltage
    limit (dashed lines). At 5000 rpm the voltage limit leaves only the currents of the flux weakening.
    """)
    return


@app.cell
def _(map_case, mo, values):
    # Choice of the speed and quantity
    index_dq = mo.ui.dropdown(
        options={
            f"{dq_map['N0']:.0f} rpm": i for i, dq_map in enumerate(values["dq_maps"])
        },
        value=f"{values['dq_maps'][0]['N0']:.0f} rpm",
        label="Speed",
    )
    name_dq = mo.ui.dropdown(
        options=list(map_case.DQ_LABELS) + list(values["dq_maps"][0]["Pmag_dict"]),
        value="efficiency",
        label="Quantity",
    )
    mo.hstack([index_dq, name_dq], justify="start")
    return index_dq, name_dq


@app.cell
def _(index_dq, map_case, name_dq, values):
    map_case.plot_dq_map(values, name_dq.value, index=index_dq.value)
    return


if __name__ == "__main__":
    app.run()
