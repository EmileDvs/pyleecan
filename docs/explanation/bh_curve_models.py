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
    # B(H) curve of the laminations: measured curve and analytical models

    The magnetic model takes the B(H) curve of the material of the laminations (`MatMagnetics.BH_curve`), or an
    analytical model when there is none (`MatMagnetics.ModelBH`), or a constant permeability (`type_BH_stator=1`,
    `type_BH_rotor=1`: `mur_lin`; 2 for an infinite one). A model also extends a measured curve beyond its last point (`is_BH_extrapolate`), by its
    parameters fitted on the curve (`ModelBH.fit_model`).

    The Toyota Prius (Z. Yang, M. Krishnamurthy and I. P. Brown, "Electromagnetic and vibrational characteristic of
    IPM over full torque-speed range", IEMDC 2013) with M400-50A laminations, at no load and at 250 A peak, with:

    - the measured B(H) curve of M400-50A;
    - a Langevin model $B = B_s (\coth(H / a) - a / H)$ fitted on it;
    - the Langevin models of the v1 case: $B_s$ = 1.46 T, $a$ = 1000 A/m (soft knee) and 25 A/m (sharp knee);
    - a constant permeability (`mur_lin`, no saturation).

    The low-field part of the curve (its initial permeability) matters little: the reluctance of the airgap dominates.
    The saturation knee sets the flux of the teeth and yokes, more at high current.

    Run it from the terminal with `uv run --group notebook marimo edit docs/explanation/bh_curve_models.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.magnetics.mag_femm import MagFEMM
    from pyleecan.material.model_bh_langevin import ModelBH_Langevin
    from pyleecan.simulation.input_current import InputCurrent
    from pyleecan.simulation.op_dq import OPdq
    from pyleecan.use_case import UseCaseSimu

    return (
        InputCurrent,
        MagFEMM,
        ModelBH_Langevin,
        OPdq,
        UseCaseSimu,
        cpu_count,
        load_machine,
        np,
        plt,
    )


@app.cell
def _(ModelBH_Langevin, load_machine, np):
    # Measured B(H) curve of the laminations of the Prius (stator and rotor: M400-50A)
    machine = load_machine("Toyota_Prius")
    BH_measured = machine.stator.mat_type.mag.get_BH()

    # Models of the laminations: Langevin fitted on the measured curve (the fit gives param1 = Bs, param2 = a), the two
    # of the v1 case
    fit = ModelBH_Langevin()
    fit.fit_model(BH=BH_measured)
    fitted = ModelBH_Langevin(Bs=fit.param1, a=fit.param2, Hmax=8000, Bmax=None)
    models = {
        "Langevin fitted": fitted,
        "Langevin a = 1000 A/m": ModelBH_Langevin(
            Bs=1.46, a=1000, Hmax=8000, Bmax=None
        ),
        "Langevin a = 25 A/m": ModelBH_Langevin(Bs=1.46, a=25, Hmax=8000, Bmax=None),
    }

    # Magnetic field of the plots [A/m]
    H_plot = np.linspace(1, 8000, 400)
    return BH_measured, H_plot, machine, models


@app.cell
def _(BH_measured, H_plot, models, plt):
    # Plot the measured curve and the models
    fig_BH, ax_BH = plt.subplots(figsize=(8, 4.5))
    ax_BH.plot(BH_measured[:, 0], BH_measured[:, 1], "k.", label="M400-50A, measured")
    for _label, _model in models.items():
        ax_BH.plot(H_plot, _model.BH_func(H_plot, _model.Bs, _model.a), label=_label)
    ax_BH.set(
        xlabel="H [A/m]",
        ylabel="B [T]",
        xlim=(0, 8000),
        title="B(H) curves of the laminations",
    )
    ax_BH.grid(True)
    ax_BH.legend()
    fig_BH
    return


@app.cell
def _(InputCurrent, MagFEMM, OPdq, UseCaseSimu, cpu_count, machine, models, np):
    # Variants of the laminations: their B(H) model (stator and rotor), or a constant permeability
    def laminations(model):
        mag = {"BH_curve": None, "ModelBH": model}
        return {
            "machine": {
                "stator": {"mat_type": {"mag": mag}},
                "rotor": {"mat_type": {"mag": mag}},
            }
        }

    bh_variants = {"measured": {}} | {
        label: laminations(model) for label, model in models.items()
    }
    bh_variants["linear"] = {"mag": {"type_BH_stator": 1, "type_BH_rotor": 1}}

    # Variants of the load: no load, and 250 A peak at the angle of the largest torque (135 degrees) [Arms]
    I0 = 250 / np.sqrt(2)
    Phi0 = np.radians(135)
    loads = {
        "no load": {"input": {"OP": OPdq(N0=1200, Id_ref=0, Iq_ref=0)}},
        "250 A": {
            "input": {
                "OP": OPdq(N0=1200, Id_ref=I0 * np.cos(Phi0), Iq_ref=I0 * np.sin(Phi0))
            }
        },
    }

    use_case = UseCaseSimu(
        name="Prius_BH_models",
        machines=[machine],
        axes={"load": loads, "B(H)": bh_variants},
        input=InputCurrent(
            OP=OPdq(N0=1200, Id_ref=0, Iq_ref=0), Na_tot=2048, Nt_tot=16
        ),
        mag=MagFEMM(is_periodicity_a=True, is_periodicity_t=True),
        nb_worker=cpu_count(),
        fast={"input": {"Nt_tot": 4}},
    )
    return (use_case,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the use case
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run the variants")
    mo.hstack([fidelity, run_button], justify="start")
    return fidelity, run_button


@app.cell
def _(fidelity, mo, run_button, use_case):
    # Wait for the button, then run every load with every B(H) model
    mo.stop(
        not run_button.value,
        mo.md("Choose the fidelity and press **Run the variants**."),
    )
    result = use_case(fidelity=fidelity.value)
    return (result,)


@app.cell
def _(mo, result):
    # Torque of each variant, and its difference with the measured curve at the same load
    rows = []
    for _label in result.variants:
        _load, _bh = _label.split(", ")
        _Tem = float(result.get_output(_label).mag.Tem_av)
        _Tem_ref = float(result.get_output(f"{_load}, measured").mag.Tem_av)
        _row = {"Load": _load, "B(H)": _bh, "Torque [N.m]": round(_Tem, 1)}
        _row["Difference with the measured curve [%]"] = (
            round(100 * (_Tem / _Tem_ref - 1), 1) if abs(_Tem_ref) > 1 else None
        )
        rows.append(_row)
    mo.vstack(
        [
            mo.md(r"""
    ## Torque

    At no load the torque is the cogging torque (its mean near zero). At 250 A (2026-12-09, FEMM 5.0): 396 N.m with the
    measured curve, 388 N.m with the Langevin model fitted on it (2 % below), 278 and 316 N.m with the models of the
    v1 case (their saturation flux density, 1.46 T, below the one of M400-50A).

    A constant permeability gives 68 N.m only (2 N.m with an infinite one): the rotor of the Prius holds its magnets
    in cavities closed by thin iron bridges, which saturate with the real material and force the flux of the magnets
    through the airgap. Without saturation the bridges short-circuit the magnets: their flux stays in the rotor, while
    the flux of the stator currents, limited by the airgap only, reaches 7 T. A linear material is no model of an
    interior permanent magnet machine.
    """),
            mo.ui.table(rows, selection=None),
        ]
    )
    return


@app.cell
def _(mo, result):
    # Choice of the load of the flux density plotted
    load_choice = mo.ui.dropdown(
        options=["no load", "250 A"], value="250 A", label="Load"
    )
    mo.vstack(
        [
            mo.md(r"""
    ## Airgap flux density

    The radial flux density over a pole pair for each B(H) model: the saturation lowers its peaks under the teeth.
    """),
            load_choice,
        ]
    )
    return (load_choice,)


@app.cell
def _(load_choice, plt, result):
    # Plot the radial airgap flux density of each B(H) model at the load chosen
    labels = [
        label for label in result.variants if label.startswith(load_choice.value + ",")
    ]
    B_list = [result.get_output(label).mag.B for label in labels]
    fig_B, ax_B = plt.subplots(figsize=(9, 4.5))
    B_list[0].plot_2D_Data(
        "angle[smallestperiod]{°}",
        "time[0]",
        component_list=["radial"],
        data_list=B_list[1:],
        legend_list=[label.split(", ")[1] for label in labels],
        fig=fig_B,
        ax=ax_B,
        is_show_fig=False,
    )
    fig_B
    return


if __name__ == "__main__":
    app.run()
