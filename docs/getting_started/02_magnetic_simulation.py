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
    # Magnetic simulation with FEMM

    The airgap flux density, the torque and the flux of the windings of the **Toyota Prius 2004** under load, computed
    by FEMM: pyleecan draws the machine in FEMM, sets its materials, currents and boundary conditions, solves each time
    step and reads the results back. FEMM 4.2 or 5.0 runs on Windows, FEMM 5.0 on Linux (see
    [FEMM](../how_to/femm.md)).

    The simulation is a use case (`UseCaseSimu`): the machine, the input and the magnetic model, called at a fidelity:
    `"full"` (the settings of the study) or `"fast"` (fewer time steps, to check the workflow).

    Run it from the terminal with `uv run --group notebook marimo edit docs/getting_started/02_magnetic_simulation.py`.
    """)
    return


@app.cell
def _():
    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import USER_DIR, load_machine

    # Load the Toyota Prius of the library (defined in 01_machine.py)
    machine = load_machine("Toyota_Prius")
    p = machine.get_pole_pair_number()
    fig_machine, _ax = machine.plot(is_show_fig=False)
    fig_machine
    return USER_DIR, machine, np, p, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The use case

    **Input** (`InputCurrent`): the operating point (speed, and the stator current as an rms amplitude `I0` and an
    angle `Phi0`, or as `Id` and `Iq`: see `04_operating_points.py`), the number of time steps over one revolution
    (`Nt_tot`) and of angles along the airgap (`Na_tot`). The electrical model is not used: the currents are given.

    **Magnetic model** (`MagFEMM`), its main settings:

    - `type_BH_stator`, `type_BH_rotor`: the B(H) curve of the laminations (0: the curve of the material, 1: a
      constant permeability `mur_lin`, 2: an infinite one);
    - `is_periodicity_a`: draw only the smallest part of the machine (here 1/8: 4 pole pairs and the anti-periodicity);
    - `is_periodicity_t`: compute only the time steps of the smallest period (here half an electrical period);
    - `nb_worker`: the number of FEMM instances solving time steps at the same time;
    - `is_get_meshsolution`: keep the mesh and the fields of FEMM in the output, for the plots below;
    - `T_mag`: the temperature of the magnets, for their remanence [degC].

    The values asked of the output (`results`) and their expected values (`references`) are part of the use case.
    """)
    return


@app.cell
def _(USER_DIR, machine, np, p):
    from multiprocessing import cpu_count

    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import InputCurrent, OPdq
    from pyleecan.use_case import Reference, UseCaseSimu

    # Operating point: 3000 rpm, 250 A peak at the angle of the maximum torque per ampere
    operating_point = OPdq(N0=3000)
    operating_point.set_I0_Phi0(I0=250 / 2**0.5, Phi0=140 * np.pi / 180)

    use_case = UseCaseSimu(
        name="Prius_FEMM",
        machines=[machine],
        # 32 time steps per electrical period over one revolution, 2048 angles along the airgap
        input=InputCurrent(OP=operating_point, Nt_tot=32 * p, Na_tot=2048),
        mag=MagFEMM(
            type_BH_stator=0,
            type_BH_rotor=0,
            is_periodicity_a=True,
            is_periodicity_t=True,
            is_get_meshsolution=True,
            T_mag=60,
        ),
        nb_worker=cpu_count(),
        results={"Tem_av": "mag.Tem_av", "Tem_rip_norm": "mag.Tem_rip_norm"},
        # Values of this use case with FEMM 5.0 (a non-regression check, not a validation)
        references=[
            Reference(
                name="Tem_av",
                value=353.6,
                rtol=0.02,
                source="v2 run, FEMM 5.0",
                fidelity="full",
            ),
            Reference(
                name="Tem_av",
                value=354.8,
                rtol=0.02,
                source="v2 run, FEMM 5.0",
                fidelity="fast",
            ),
        ],
        # Fewer time steps at the fidelity "fast"
        fast={"input": {"Nt_tot": 8 * p}},
        save_path=f"{USER_DIR}/getting_started/Prius_FEMM.json",
    )
    return (use_case,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the use case
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run FEMM")
    mo.hstack([fidelity, run_button], justify="start")
    return fidelity, run_button


@app.cell
def _(fidelity, mo, run_button, use_case):
    # Wait for the button, then run FEMM (a FEMM window may open in the background)
    mo.stop(not run_button.value, mo.md("Choose the fidelity and press **Run FEMM**."))
    result = use_case(fidelity=fidelity.value)
    output = result.get_output()
    return output, result


@app.cell(hide_code=True)
def _(mo, output, result):
    mo.md(f"""
    ## Results

    The output holds the results of the magnetic model (`output.mag`): the time and angle axes, the airgap flux density
    `B` (radial and tangential), the torque `Tem`, its mean `Tem_av` and ripple (`Tem_rip_pp`, `Tem_rip_norm`), the
    flux of the windings `Phi_wind` and their electromotive force `emf`. The fields are data objects: they convert their
    units, interpolate, give their spectrum and handle the periodicities.

    Mean torque: **{result.values["Tem_av"]:.1f} N.m**, ripple **{100 * result.values["Tem_rip_norm"]:.1f} %** of it;
    {output.mag.Tem.values.size} time steps computed (the periodicity) for {output.simu.input.Nt_tot} over the
    revolution.
    """)
    return


@app.cell
def _(output, plt):
    # Plot the radial airgap flux density at the first time step, and its spectrum
    fig_B, (ax_angle, ax_wave) = plt.subplots(1, 2, figsize=(12, 4))
    output.mag.B.plot_2D_Data(
        "angle{°}",
        "time[0]",
        component_list=["radial"],
        fig=fig_B,
        ax=ax_angle,
        is_show_fig=False,
    )
    output.mag.B.plot_2D_Data(
        "wavenumber=[0,76]",
        "time[0]",
        component_list=["radial"],
        fig=fig_B,
        ax=ax_wave,
        is_show_fig=False,
    )
    fig_B
    return


@app.cell
def _(output, plt):
    # Plot the tangential airgap flux density at the first time step
    fig_Bt, ax_Bt = plt.subplots(figsize=(8, 4))
    output.mag.B.plot_2D_Data(
        "angle{°}",
        "time[0]",
        component_list=["tangential"],
        fig=fig_Bt,
        ax=ax_Bt,
        is_show_fig=False,
    )
    fig_Bt
    return


@app.cell
def _(output, plt):
    # Plot the torque over the revolution (rebuilt from the steps of the period)
    fig_Tem, ax_Tem = plt.subplots(figsize=(8, 4))
    output.mag.Tem.plot_2D_Data("time", fig=fig_Tem, ax=ax_Tem, is_show_fig=False)
    fig_Tem
    return


@app.cell
def _(output):
    # Plot the radial flux density over angle and time
    fig_B3D = output.mag.B.components["radial"].plot_3D_Data(
        "angle{°}", "time", is_show_fig=False
    )
    fig_B3D
    return


@app.cell
def _(USER_DIR, mo, output):
    # Plot the flux density in the stator from the mesh solution of FEMM (an image of PyVista)
    path_mesh = f"{USER_DIR}/getting_started/Prius_B_stator.png"
    output.mag.get_meshsolution().get_group("stator core").plot_contour(
        label="B",
        clim=[0, 3],
        save_path=path_mesh,
        is_show_fig=False,
    )
    mo.image(path_mesh)
    return


@app.cell
def test_magnetic_simulation(use_case):
    # Run the use case at the fidelity "fast" and check its references
    use_case(fidelity="fast").check()
    return


if __name__ == "__main__":
    app.run()
