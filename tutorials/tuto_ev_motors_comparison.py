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
    # Comparison of traction motors of electric vehicles

    Five interior permanent magnet machines of the library, each one with its own drive, compared on the same
    operating points: the torque, the output power, the losses by type and the efficiency, computed by FEMM at full
    current for a few current angles, at two speeds.

    One use case, **`UseCaseSimu`**: its simulation (the electrical, magnetic and loss models, and a `VarLoadCurrent`
    of the operating points), and its comparison axis, the machines (each variant: a machine, its loss models and its
    operating points), run as a parameter sweep (`VarParamSweep`). Run the machines all at once, or a few at a time:
    the comparison grows with the machines computed.

    A use case is called at a fidelity: `"full"` (the settings of the study) or `"fast"` (fewer time steps, to check the
    workflow). Run it from the terminal with
    `uv run --group notebook marimo edit tutorials/tuto_ev_motors_comparison.py`; for the efficiency map of one of these
    machines, see `tuto_efficiency_map.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.electrical import Electrical
    from pyleecan.machine import MachineIPMSM
    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import (
        DataKeeper,
        InputCurrent,
        OPdq,
        OPMatrix,
        VarLoadCurrent,
    )
    from pyleecan.use_case import UseCaseSimu

    return (
        DataKeeper,
        Electrical,
        InputCurrent,
        MachineIPMSM,
        MagFEMM,
        OPMatrix,
        OPdq,
        UseCaseSimu,
        VarLoadCurrent,
        cpu_count,
        load_machine,
        np,
        plt,
    )


@app.cell
def _(mo):
    mo.md(r"""
    ## The machines, their drives and the operating points

    Each machine has the limits of its own drive: the DC bus voltage `Vdc` and the maximum RMS phase current
    `Irms_max` (for the moment a 400 V bus and 250 Arms for every machine: change them in the cell below). The
    operating points of each machine: its maximum current at the current angles `Phi0` (90° is the q axis, the
    angles above it weaken the flux), at the speeds `N0`. The current is imposed: the voltage is not limited (the
    efficiency map of `tuto_efficiency_map.py` limits it to `Vdc / sqrt(6)`).
    """)
    return


@app.cell
def _(np):
    # Drive of each machine: DC bus voltage [V], maximum RMS phase current [Arms]
    DRIVES = {
        "Toyota_Prius": {"Vdc": 400, "Irms_max": 250},
        "Jaguar_I_Pace": {"Vdc": 400, "Irms_max": 250},
        "Tesla_model_3": {"Vdc": 400, "Irms_max": 250},
        "BMW_i3": {"Vdc": 400, "Irms_max": 250},
        "Stellantis_IPMSM_test": {"Vdc": 400, "Irms_max": 250},
    }

    # Speeds of the operating points [rpm]
    N0_LIST = [2000.0, 5000.0]
    # Current angles of the operating points [rad]
    PHI0_LIST = np.radians([90, 105, 120, 135, 150])
    return DRIVES, N0_LIST, PHI0_LIST


@app.cell
def _(DRIVES, MachineIPMSM, load_machine, mo):
    # Load the machines of the library (the class types the machines)
    machines = {name: load_machine(name, MachineIPMSM) for name in DRIVES}

    # Main dimensions of each machine and the limits of its drive
    mo.ui.table(
        [
            {
                "Machine": name,
                "Poles": 2 * machine.stator.get_pole_pair_number(),
                "Slots": machine.stator.get_Zs(),
                "Stator outer diameter [mm]": round(2e3 * machine.stator.Rext, 1),
                "Stack length [mm]": round(1e3 * machine.stator.L1, 1),
                "Skew": machine.rotor.skew is not None,
                "Vdc [V]": DRIVES[name]["Vdc"],
                "Irms_max [Arms]": DRIVES[name]["Irms_max"],
            }
            for name, machine in machines.items()
        ],
        selection=None,
    )
    return (machines,)


@app.cell
def _(
    DRIVES,
    DataKeeper,
    Electrical,
    InputCurrent,
    MagFEMM,
    N0_LIST,
    OPMatrix,
    OPdq,
    PHI0_LIST,
    UseCaseSimu,
    VarLoadCurrent,
    cpu_count,
    machines,
    np,
):
    def get_op_matrix(Irms_max):
        """Operating points: the maximum current at each current angle and speed."""
        op_matrix = OPMatrix()
        op_matrix.set_OP_array(
            np.array([[N0, Irms_max, Phi0] for N0 in N0_LIST for Phi0 in PHI0_LIST]),
            "N0",
            "I0",
            "Phi0",
        )
        return op_matrix

    def make_use_case(names):
        """Use case comparing the machines named: each variant a machine, its loss models and its operating points."""
        # Changes of the simulation for each machine
        variants = {
            name: {
                "machine": machines[name],
                "elec": {
                    "loss_dict": Electrical().get_loss_models(machine=machines[name])
                },
                "mag": {"loss_dict": MagFEMM().get_loss_models(machine=machines[name])},
                "var_simu": {"OP_matrix": get_op_matrix(DRIVES[name]["Irms_max"])},
            }
            for name in names
        }

        # Simulation of the first machine (the variants change it), its operating points in a VarLoadCurrent
        first = names[0]
        return UseCaseSimu(
            name="EV_motors_comparison",
            description="Torque, losses and efficiency of traction machines at full current (FEMM)",
            machines=[machines[first]],
            axes={"machine": variants},
            # Reference simulation: the q-axis current at the first speed [Arms]
            input=InputCurrent(
                OP=OPdq(N0=N0_LIST[0], Id_ref=0, Iq_ref=DRIVES[first]["Irms_max"]),
                Nt_tot=40,
                Na_tot=1024,
                is_periodicity_t=True,
                is_periodicity_a=True,
            ),
            # Stator winding temperature [degC]
            elec=Electrical(Tsta=120),
            mag=MagFEMM(is_periodicity_a=True, is_periodicity_t=True),
            # Operating points, and the current angle kept for the plots (x axis)
            var_simu=VarLoadCurrent(
                OP_matrix=get_op_matrix(DRIVES[first]["Irms_max"]),
                datakeeper_list=[
                    DataKeeper(
                        name="Current angle",
                        symbol="Phi0",
                        unit="deg",
                        keeper="lambda output: __import__('numpy').degrees(output.elec.OP.get_I0_Phi0()['Phi0'])",
                    )
                ],
            ),
            # FEMM simulations in parallel on every processor
            nb_worker=cpu_count(),
            # Fewer time steps at the fidelity "fast"
            fast={"input": {"Nt_tot": 16}},
        )

    return (make_use_case,)


@app.cell
def _(DRIVES, mo):
    # Choice of the machines, of the fidelity, and button running them
    selection = mo.ui.multiselect(
        options=list(DRIVES), value=list(DRIVES), label="Machines"
    )
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run the machines selected")

    mo.hstack([selection, fidelity, run_button], justify="start")
    return fidelity, run_button, selection


@app.cell
def _(mo):
    # Results by machine, kept between the runs
    get_results, set_results = mo.state({})
    return get_results, set_results


@app.cell
def _(fidelity, get_results, make_use_case, mo, run_button, selection, set_results):
    # Wait for the button and a selection
    mo.stop(
        not run_button.value or not selection.value,
        mo.md(
            "Choose the machines and the fidelity, and press **Run the machines selected**."
        ),
    )

    # Run the machines selected (one variant each, in a parameter sweep)
    result = make_use_case(selection.value)(fidelity=fidelity.value)

    # Keep the multi-simulation of the operating points of each machine (XOutput)
    new_results = {
        _name: {"xoutput": result.output.get_output(_index), "fidelity": fidelity.value}
        for _index, _name in enumerate(result.variants)
    }
    set_results({**get_results(), **new_results})
    return


@app.cell
def _(get_results, mo):
    # Machines computed so far
    results = get_results()
    mo.stop(not results, mo.md("No machine computed yet."))
    mo.md(
        "Machines computed: "
        + ", ".join(
            f"**{name}** ({values['fidelity']})" for name, values in results.items()
        )
    )
    return (results,)


@app.cell
def _(mo):
    mo.md(r"""
    ## Torque against the current angle

    At the maximum current, the torque of each machine against the current angle (at the first speed: the torque of
    a current does not depend on the speed). The angle of the largest torque is the angle of the maximum torque per
    ampere (MTPA) at this current: the reluctance torque of the interior magnets moves it above 90°.
    """)
    return


@app.cell
def _(N0_LIST, PHI0_LIST, results):
    # Plot the torque against the current angle at the first speed, one curve per machine (XOutput.plot_compare);
    # the points of the first speed come first in each multi-simulation
    xoutputs = [values["xoutput"] for values in results.values()]
    fig_angle, _ = xoutputs[0].plot_compare(
        xoutputs[1:],
        "Phi0",
        "Tem_av",
        idx=slice(0, len(PHI0_LIST)),
        legends=list(results),
        title=f"Torque at the maximum current, {N0_LIST[0]:.0f} rpm",
        is_show_fig=False,
    )
    fig_angle
    return (xoutputs,)


@app.cell
def _(mo):
    mo.md(r"""
    The efficiency at each speed against the current angle: the losses of the operating points against their output
    power. The Joule losses depend on the current only; the core losses grow with the speed (frequency) and change
    with the flux (lower in flux weakening, at the larger angles).
    """)
    return


@app.cell
def _(N0_LIST, PHI0_LIST, plt, results, xoutputs):
    # Plot the efficiency against the current angle at each speed
    fig_eff, axes_eff = plt.subplots(1, len(N0_LIST), figsize=(13, 4.5), sharey=True)
    for _i, (_ax, _N0) in enumerate(zip(axes_eff, N0_LIST, strict=True)):
        _points = slice(_i * len(PHI0_LIST), (_i + 1) * len(PHI0_LIST))
        xoutputs[0].plot_compare(
            xoutputs[1:],
            "Phi0",
            r"\eta",
            idx=_points,
            legends=list(results),
            title=f"Efficiency at the maximum current, {_N0:.0f} rpm",
            fig=fig_eff,
            ax=_ax,
            is_show_fig=False,
        )
    fig_eff.tight_layout()
    fig_eff
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Power, losses and efficiency at the MTPA angle

    At each speed, the operating point of the largest torque of each machine: its output power, its losses by type
    (the Joule losses of the stator winding at its temperature, the core losses of the stator and rotor, the proximity
    losses of the winding, the losses of the magnets) and its efficiency.
    """)
    return


@app.cell
def _(N0_LIST, np, results):
    # Losses by type: symbol of the keeper of the multi-simulation, label
    LOSSES = {
        "L_{joule}": "Joule",
        "L_{sta}": "Stator core",
        "L_{rot}": "Rotor core",
        "L_{prox}": "Proximity",
        "L_{mag}": "Magnets",
    }

    # Operating point of the largest torque of each machine at each speed (values of its data keepers)
    mtpa_points = []
    for _name, _result in results.items():
        _xoutput = _result["xoutput"]
        _values = {
            symbol: np.array(_xoutput[symbol].result, dtype=float)
            for symbol in _xoutput.keys()
        }
        for _N0 in N0_LIST:
            _indices = np.flatnonzero(_values["N0"] == _N0)
            _i = _indices[np.nanargmax(_values["Tem_av"][_indices])]
            mtpa_points.append(
                {
                    "Machine": _name,
                    "Speed [rpm]": round(_N0),
                    "Current angle [°]": round(float(_values["Phi0"][_i])),
                    "Torque [N.m]": round(float(_values["Tem_av"][_i]), 1),
                    "Output power [kW]": round(float(_values["P_{out}"][_i]) / 1e3, 1),
                    "Efficiency [%]": round(float(_values["\\eta"][_i]), 2),
                    **{
                        f"{label} [W]": round(float(_values[symbol][_i]), 1)
                        for symbol, label in LOSSES.items()
                        if symbol in _values
                    },
                }
            )
    return LOSSES, mtpa_points


@app.cell
def _(mo, mtpa_points):
    mo.ui.table(mtpa_points, selection=None)
    return


@app.cell
def _(LOSSES, N0_LIST, mtpa_points, np, plt):
    # Plot the losses by type (stacked) and the efficiency of each machine at each speed
    fig_loss, axes_loss = plt.subplots(1, len(N0_LIST), figsize=(13, 4.5), sharey=True)
    for _ax, _N0 in zip(axes_loss, N0_LIST, strict=True):
        _points = [point for point in mtpa_points if point["Speed [rpm]"] == round(_N0)]
        _names = [point["Machine"] for point in _points]
        _bottom = np.zeros(len(_points))
        for _label in LOSSES.values():
            _height = np.array([point.get(f"{_label} [W]", 0.0) for point in _points])
            _ax.bar(_names, _height, bottom=_bottom, label=_label)
            _bottom += _height

        # Write the efficiency above each bar
        for _x, (_point, _top) in enumerate(zip(_points, _bottom, strict=True)):
            _ax.annotate(
                f"{_point['Efficiency [%]']:.1f} %",
                (_x, _top),
                ha="center",
                va="bottom",
            )
        _ax.set(title=f"Losses at the MTPA angle, {_N0:.0f} rpm", ylabel="Losses [W]")
        _ax.tick_params(axis="x", labelrotation=30)
        _ax.grid(True, axis="y")
    axes_loss[-1].legend()
    fig_loss.tight_layout()
    fig_loss
    return


if __name__ == "__main__":
    app.run()
