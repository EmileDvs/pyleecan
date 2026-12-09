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
    # Airgap surface force and the Maxwell tensor

    `ForceMT` computes the airgap surface force (AGSF) with the Maxwell stress tensor, from the airgap flux density of
    the magnetic model on a circle of the airgap (radius `Rag`, by default its middle):

    $$P_r = \frac{B_r^2 - B_t^2}{2 \mu_0}, \qquad P_t = \frac{B_r B_t}{\mu_0}$$

    The integral of the tangential force gives the torque whatever the radius; the force density itself depends on
    the radius: its harmonics of high wavenumber decay from the surface where they are created. Applied on the stator
    bore (vibrations, noise), the AGSF computed in the middle of the airgap misses part of the slotting harmonics: the
    limit studied by R. Pile et al., "Application Limits of the Airgap Maxwell Tensor", CEFC 2018 (the transfer of the
    AGSF to the stator bore, `Force.is_agsf_transfer`, corrects it).

    1. **A slotless machine** (`Slotless_CEFC`, inspired from Pile et al., with interior magnets): the AGSF at no load
       at three radii of the airgap.
    2. **A SynRM** (`SynRM_001`, of the Syr-e r29 software): the AGSF of a slotted machine with currents, in space and
       in time.
    3. **The Benchmark machine** (12 slots, 10 poles): the AGSF on the stator bore, transferred from the middle of the
       airgap (R. Pile et al., "Analytical study of air-gap surface force: application to electrical machines", Open
       Physics 18(1), 2020).

    Run it from the terminal with `uv run --group notebook marimo edit docs/explanation/airgap_surface_force.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.force.force_mt import ForceMT
    from pyleecan.magnetics.mag_femm import MagFEMM
    from pyleecan.simulation.input_current import InputCurrent
    from pyleecan.simulation.op_dq import OPdq
    from pyleecan.use_case import UseCaseSimu

    return (
        ForceMT,
        InputCurrent,
        MagFEMM,
        OPdq,
        UseCaseSimu,
        cpu_count,
        load_machine,
        np,
        plt,
    )


@app.cell
def _(ForceMT, InputCurrent, MagFEMM, OPdq, UseCaseSimu, cpu_count, load_machine):
    # Slotless machine at no load: the AGSF at 10, 50 and 90 % of the airgap (from the rotor)
    slotless = load_machine("Slotless_CEFC")
    R_rotor, R_stator = slotless.rotor.Rext, slotless.stator.Rint
    radii = {
        f"{k} % of the airgap": R_rotor + k / 100 * (R_stator - R_rotor)
        for k in (10, 50, 90)
    }
    slotless_case = UseCaseSimu(
        name="Slotless_AGSF_radius",
        machines=[slotless],
        axes={
            "radius": {
                label: {"mag": {"Rag_enforced": R}} for label, R in radii.items()
            }
        },
        input=InputCurrent(OP=OPdq(N0=1200, Id_ref=0, Iq_ref=0), Na_tot=2048, Nt_tot=1),
        # The radius of the flux density applies without the sliding band, on the whole machine
        mag=MagFEMM(
            type_BH_stator=0,
            type_BH_rotor=0,
            is_sliding_band=False,
            is_periodicity_a=False,
            is_periodicity_t=False,
        ),
        force=ForceMT(),
        nb_worker=cpu_count(),
    )

    # SynRM at its nominal current (28.7 A peak), 50 Hz, current angle 60 degrees: the AGSF over an electrical period
    synrm = load_machine("SynRM_001")
    input_synrm = InputCurrent(OP=OPdq(N0=1500), Na_tot=2016, Nt_tot=64)
    input_synrm.set_Id_Iq(I0=28.6878 / 2**0.5, Phi0=60 / 180 * 3.141592653589793)
    synrm_case = UseCaseSimu(
        name="SynRM_AGSF",
        machines=[synrm],
        input=input_synrm,
        mag=MagFEMM(
            type_BH_stator=0,
            type_BH_rotor=0,
            is_periodicity_a=True,
            is_periodicity_t=True,
        ),
        force=ForceMT(is_periodicity_a=True, is_periodicity_t=True),
        nb_worker=cpu_count(),
        fast={"input": {"Nt_tot": 16}},
    )

    # Benchmark machine at no load: the AGSF at 99 % of the airgap, computed there (fine and coarse meshes) or
    # transferred from the middle of the airgap (coarse mesh)
    benchmark = load_machine("Benchmark")
    R_bore = benchmark.rotor.Rext + 0.99 * (
        benchmark.stator.Rint - benchmark.rotor.Rext
    )
    transfer = {
        "is_agsf_transfer": True,
        "Rsbo_enforced_transfer": R_bore,
        "max_wavenumber_transfer": 100,
    }
    transfer_case = UseCaseSimu(
        name="Benchmark_AGSF_transfer",
        machines=[benchmark],
        axes={
            "method": {
                "direct, fine mesh": {"mag": {"Rag_enforced": R_bore}},
                "transferred, coarse mesh": {
                    "mag": {"Kmesh_fineness": 1},
                    "force": transfer,
                },
                "direct, coarse mesh": {
                    "mag": {"Rag_enforced": R_bore, "Kmesh_fineness": 1}
                },
            }
        },
        input=InputCurrent(
            OP=OPdq(N0=1200, Id_ref=0, Iq_ref=0), Na_tot=5 * 2**8, Nt_tot=2
        ),
        # The whole machine without the sliding band (the radius of the flux density), a fine mesh by default
        mag=MagFEMM(
            type_BH_stator=1,
            type_BH_rotor=1,
            is_sliding_band=False,
            is_periodicity_a=False,
            is_periodicity_t=False,
            Kmesh_fineness=4,
        ),
        force=ForceMT(),
        nb_worker=cpu_count(),
    )
    return slotless, slotless_case, synrm, synrm_case, transfer_case


@app.cell
def _(mo):
    # Choice of the fidelity and button running the use cases
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run the simulations")
    mo.hstack([fidelity, run_button], justify="start")
    return fidelity, run_button


@app.cell
def _(fidelity, mo, run_button, slotless_case, synrm_case, transfer_case):
    # Wait for the button, then run both use cases (FEMM)
    mo.stop(
        not run_button.value,
        mo.md("Choose the fidelity and press **Run the simulations**."),
    )
    slotless_result = slotless_case(fidelity=fidelity.value)
    synrm_result = synrm_case(fidelity=fidelity.value)
    transfer_result = transfer_case(fidelity=fidelity.value)
    return slotless_result, synrm_result, transfer_result


@app.cell
def _(mo, slotless):
    mo.md(rf"""
    ## Slotless machine: the AGSF across the airgap

    Without slots, the flux density of the magnets has the wavenumbers of the poles ($p$ = {slotless.get_pole_pair_number()}:
    odd multiples of $p$), and the radial AGSF, its square, the even multiples of $p$ (0, 2p, 4p...). The radius of the
    flux density is set by `Rag_enforced`, which applies without the sliding band (`is_sliding_band=False`, the whole
    machine; with the band the flux density is the one of the band, `Rag_enforced` ignored with a warning).

    Across this thin airgap (0.75 mm for a pole pitch of 63 mm) the harmonics of the magnets change by a few percent
    only (the table): a harmonic of wavenumber $r$ decays over a length of the order of $R / r$, much longer than the
    airgap for these low wavenumbers. The radius matters for the harmonics whose wavelength is of the order of the
    airgap, the slotting harmonics of a slotted machine: their AGSF in the middle of the airgap differs from the one
    on the stator bore by 25 % on the Benchmark machine (`tests/src_pyleecan/force/test_force_agsf_transfer.py`).
    """)
    return


@app.cell
def _(plt, slotless_result):
    # Plot the spectrum of the radial AGSF at each radius
    labels = slotless_result.variants
    agsf = [slotless_result.get_output(label).force.AGSF for label in labels]
    fig_slotless, ax_slotless = plt.subplots(figsize=(9, 4.5))
    agsf[0].plot_2D_Data(
        "wavenumber=[0,40]",
        "time[0]",
        component_list=["radial"],
        data_list=agsf[1:],
        legend_list=labels,
        fig=fig_slotless,
        ax=ax_slotless,
        is_show_fig=False,
    )
    fig_slotless
    return agsf, labels


@app.cell
def _(agsf, labels, mo, np, slotless):
    # Amplitude of the harmonics 2p and 4p at each radius, relative to the one at 10 % of the airgap
    p = slotless.get_pole_pair_number()
    rows = []
    for _label, _agsf in zip(labels, agsf, strict=True):
        _spectrum = _agsf.get_rphiz_along("wavenumber", "time[0]")
        _r, _P = _spectrum["wavenumber"], np.abs(np.squeeze(_spectrum["radial"]))
        rows.append(
            {
                "Radius": _label,
                **{
                    f"r = {k * p} [N/m2]": round(float(_P[_r == k * p][0]), 1)
                    for k in (0, 2, 4)
                },
            }
        )
    mo.ui.table(rows, selection=None)
    return


@app.cell
def _(mo, synrm):
    mo.md(rf"""
    ## SynRM: the AGSF of a slotted machine with currents

    With {synrm.stator.get_Zs()} slots and $p$ = {synrm.get_pole_pair_number()}, the AGSF has the even multiples of
    $p$ (the fundamental field), and the slotting harmonics around the multiples of the slot number, modulated by the
    rotor flux barriers; in time, the multiples of twice the electrical frequency, and the slotting frequencies.
    """)
    return


@app.cell
def _(plt, synrm_result):
    # Plot the radial AGSF in space and its spectrum at the first time step, then its spectrum in time
    agsf_synrm = synrm_result.get_output().force.AGSF
    fig_synrm, axes_synrm = plt.subplots(1, 3, figsize=(16, 4.5))
    agsf_synrm.plot_2D_Data(
        "angle{°}",
        "time[0]",
        component_list=["radial"],
        fig=fig_synrm,
        ax=axes_synrm[0],
        is_show_fig=False,
    )
    agsf_synrm.plot_2D_Data(
        "wavenumber=[0,78]",
        "time[0]",
        component_list=["radial"],
        fig=fig_synrm,
        ax=axes_synrm[1],
        is_show_fig=False,
    )
    agsf_synrm.plot_2D_Data(
        "freqs=[0,1000]",
        "angle[0]",
        component_list=["radial"],
        fig=fig_synrm,
        ax=axes_synrm[2],
        is_show_fig=False,
    )
    fig_synrm.tight_layout()
    fig_synrm
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Benchmark: the AGSF on the stator bore, transferred

    The finite elements are the most accurate in the middle of the airgap, the force acts on the stator bore. The
    transfer law of Pile et al. (`ForceMT(is_agsf_transfer=True)`) computes the AGSF on the bore (radius
    `Rsbo_enforced_transfer`, the bore by default) from the one of the middle of the airgap, wavenumber by wavenumber
    (up to `max_wavenumber_transfer`). At 99 % of the airgap: the AGSF computed there on a fine mesh (the reference),
    transferred from a coarse mesh, and computed there on the coarse mesh. The tangential component shows the
    difference: the coarse mesh near the bore loses the slotting harmonics, the transfer from the middle of the airgap
    keeps them, more and more as the wavenumber grows. (Its validation: `tests/src_pyleecan/force/test_force_agsf_transfer.py`.)
    """)
    return


@app.cell
def _(plt, transfer_result):
    # Plot the spectrum of the tangential AGSF of the three methods, then up to the wavenumber 100
    methods = transfer_result.variants
    agsf_methods = [transfer_result.get_output(label).force.AGSF for label in methods]
    fig_transfer, axes_transfer = plt.subplots(1, 2, figsize=(14, 4.5))
    for ax_transfer, wavenumbers in zip(
        axes_transfer, ("wavenumber=[0,22]", "wavenumber=[0,100]"), strict=True
    ):
        agsf_methods[0].plot_2D_Data(
            wavenumbers,
            "time[0]",
            component_list=["tangential"],
            data_list=agsf_methods[1:],
            legend_list=methods,
            is_auto_ticks=False,
            fig=fig_transfer,
            ax=ax_transfer,
            is_show_fig=False,
        )
    fig_transfer.tight_layout()
    fig_transfer
    return


if __name__ == "__main__":
    app.run()
