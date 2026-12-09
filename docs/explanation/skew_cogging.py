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
    # Skew of a rotor and cogging torque

    A rotor skewed in steps (`Skew(type_skew="linear", is_step=True)`) is computed slice by slice: one 2D FEMM model per
    step, the rotor of each slice turned by its skew angle, the torque the mean of the torques of the slices. Skewing
    shifts the cogging torque of each slice by a fraction of its period: the harmonics cancel when the shifts cover the
    period.

    The machine: an SPMSM with 12 slots and 4 poles (`SPMSM_skew`), at no load. The skew angle of `Nstep` steps is the
    one of W. Fei and Z. Q. Zhu, "Comparison of Cogging Torque Reduction in Permanent Magnet Brushless Machines by
    Conventional and Herringbone Skewing Techniques", IEEE Transactions on Energy Conversion, 28(3), 2013 (eq. 5):

    $$\theta_{skew} = \frac{2\pi}{\mathrm{lcm}(Z_s, 2p)} \frac{N_{step} - 1}{N_{step}}$$

    the period of the cogging torque ($2\pi / \mathrm{lcm}(Z_s, 2p)$) split in `Nstep` equal shifts.

    **Limits of the model**: the slices are independent 2D models: no axial flux between them, no end effects; the
    steps are ideal (no interaction at the step boundaries).

    Run it from the terminal with `uv run --group notebook marimo edit docs/explanation/skew_cogging.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.machine.skew import Skew
    from pyleecan.magnetics.mag_femm import MagFEMM
    from pyleecan.simulation.input_current import InputCurrent
    from pyleecan.simulation.op_dq import OPdq
    from pyleecan.use_case import UseCaseSimu

    return (
        InputCurrent,
        MagFEMM,
        OPdq,
        Skew,
        UseCaseSimu,
        cpu_count,
        load_machine,
        np,
        plt,
    )


@app.cell
def _(InputCurrent, MagFEMM, OPdq, Skew, UseCaseSimu, cpu_count, load_machine, np):
    # Machine without skew, its numbers of slots and pole pairs
    machine = load_machine("SPMSM_skew")
    machine.rotor.skew = None
    Zs = machine.stator.get_Zs()
    p = machine.get_pole_pair_number()

    # Skew angle of Fei and Zhu: the period of the cogging torque split in Nstep shifts [rad]
    def skew_angle(Nstep):
        return 2 * np.pi * (Nstep - 1) / (Nstep * np.lcm(Zs, 2 * p))

    # Variants: the rotor without skew, then skewed in 2 to 5 steps (rate: the angle over a slot pitch)
    variants = {"no skew": {}}
    for Nstep in range(2, 6):
        skewed = machine.model_copy(deep=True)
        skewed.rotor.skew = Skew(
            type_skew="linear",
            is_step=True,
            rate=skew_angle(Nstep) * Zs / (2 * np.pi),
            Nstep=Nstep,
        )
        variants[f"{Nstep} steps"] = {"machine": skewed}

    use_case = UseCaseSimu(
        name="SPMSM_skew_cogging",
        machines=[machine],
        axes={"skew": variants},
        # No current: the cogging torque, over one revolution sampled finely
        input=InputCurrent(
            OP=OPdq(N0=1200, Id_ref=0, Iq_ref=0), Na_tot=1600, Nt_tot=480
        ),
        mag=MagFEMM(is_periodicity_a=True, is_periodicity_t=True, Kmesh_fineness=0.5),
        nb_worker=cpu_count(),
        # Fewer time steps at the fidelity "fast"
        fast={"input": {"Nt_tot": 160}},
    )
    return (use_case,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the use case
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run the skews")
    mo.hstack([fidelity, run_button], justify="start")
    return fidelity, run_button


@app.cell
def _(fidelity, mo, run_button, use_case):
    # Wait for the button, then run the variants (one FEMM model per slice)
    mo.stop(
        not run_button.value, mo.md("Choose the fidelity and press **Run the skews**.")
    )
    result = use_case(fidelity=fidelity.value)
    return (result,)


@app.cell
def _(mo):
    mo.md(r"""
    ## Cogging torque against the rotor position

    The torque of each variant over a cogging period, then its peak-to-peak value. `Nstep` equal shifts of the cogging
    torque over its period cancel its harmonics, except the multiples of `Nstep`: with 2 steps the even harmonics
    remain, with 3 steps the multiples of 3. Here 3 steps leave more cogging torque than 2 (0.009 against 0.004 N.m,
    for 0.20 N.m without skew): the 3rd harmonic of the cogging torque of this machine is larger than its 2nd. More
    steps approach a continuous skew, which cancels every harmonic of the period.
    """)
    return


@app.cell
def _(plt, result):
    # Plot the torque of each variant against the rotor angle (the first one with the others)
    outputs = [result.get_output(label) for label in result.variants]
    fig_torque, ax_torque = plt.subplots(figsize=(9, 4.5))
    outputs[0].mag.Tem.plot_2D_Data(
        "time->angle_rotor",
        data_list=[out.mag.Tem for out in outputs[1:]],
        legend_list=result.variants,
        x_min=0,
        x_max=30,
        fig=fig_torque,
        ax=ax_torque,
        is_show_fig=False,
    )
    fig_torque
    return (outputs,)


@app.cell
def _(np, outputs, plt, result):
    # Plot the peak-to-peak cogging torque against the number of steps
    ripple = np.array([out.mag.Tem_rip_pp for out in outputs])
    fig_ripple, ax_ripple = plt.subplots(figsize=(7, 4))
    ax_ripple.bar(result.variants, ripple)
    for _x, _value in enumerate(ripple):
        ax_ripple.annotate(
            f"{100 * _value / ripple[0]:.0f} %", (_x, _value), ha="center", va="bottom"
        )
    ax_ripple.set(
        ylabel="Peak-to-peak cogging torque [N.m]",
        title="Cogging torque against the skew",
    )
    ax_ripple.grid(True, axis="y")
    fig_ripple
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Torque of the slices

    The torque of each slice of a skewed rotor (`Tem_slice`): the same cogging torque shifted by the skew angle of the
    slice; their mean is the torque of the machine.
    """)
    return


@app.cell
def _(mo, result):
    # Choice of the skew whose slices are plotted
    skew_choice = mo.ui.dropdown(
        options=result.variants[1:], value=result.variants[-1], label="Skew"
    )
    skew_choice
    return (skew_choice,)


@app.cell
def _(plt, result, skew_choice):
    # Plot the torque of each slice of the skew chosen
    fig_slices, ax_slices = plt.subplots(figsize=(9, 4.5))
    result.get_output(skew_choice.value).mag.Tem_slice.plot_2D_Data(
        "time->angle_rotor",
        "z[smallestpattern]",
        x_min=0,
        x_max=30,
        fig=fig_slices,
        ax=ax_slices,
        is_show_fig=False,
    )
    fig_slices
    return


if __name__ == "__main__":
    app.run()
