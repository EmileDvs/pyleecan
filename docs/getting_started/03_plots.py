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
    # Plot the results

    The fields computed by pyleecan (airgap flux density, torque, forces, fluxes...) are data objects (`DataTime`,
    `DataFreq`, `VectorField`): they hold their axes and units, so one command plots a field along any of its axes, a
    slice of it, its spectrum, in other units, or several fields compared, whatever their discretization.

    - `plot_2D_Data`: a field along one axis (time, angle, freqs, wavenumber, phase...);
    - `plot_3D_Data`: a field along two axes (surface, flat view, 2D spectrum).

    The fields come from two FEMM simulations of the **Toyota Prius**, run as one use case of two variants: under load
    and in open circuit. Run it from the terminal with
    `uv run --group notebook marimo edit docs/getting_started/03_plots.py`.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan.definitions import dict_2D, dict_3D
    from pyleecan.force import ForceMT
    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import InputCurrent, OPdq
    from pyleecan.use_case import Reference, UseCaseSimu

    def figure(plot, *args, **kwargs):
        """Figure of a plot method of a field (drawn, not shown in a window)."""
        plot(*args, is_show_fig=False, **kwargs)
        return plt.gcf()

    return (
        ForceMT,
        InputCurrent,
        MagFEMM,
        OPdq,
        Reference,
        UseCaseSimu,
        cpu_count,
        dict_2D,
        dict_3D,
        figure,
        np,
    )


@app.cell
def _(ForceMT, InputCurrent, MagFEMM, OPdq, Reference, UseCaseSimu, cpu_count, np):
    # Operating point: 1000 rpm, 250 A peak at the angle of the maximum torque per ampere
    operating_point = OPdq(N0=1000)
    operating_point.set_I0_Phi0(I0=250 / np.sqrt(2), Phi0=140 * np.pi / 180)

    use_case = UseCaseSimu(
        name="Prius_plots",
        machines=["Toyota_Prius"],
        # 2016 angles along the airgap, 400 time steps over the revolution
        input=InputCurrent(OP=operating_point, Na_tot=252 * 8, Nt_tot=50 * 8),
        mag=MagFEMM(is_periodicity_a=True, is_periodicity_t=True),
        force=ForceMT(is_periodicity_a=True, is_periodicity_t=True),
        # Two variants: the load, and the open circuit (no current)
        axes={
            "load": {
                "load": {},
                "open circuit": {"input": {"OP": {"Id_ref": 0, "Iq_ref": 0}}},
            }
        },
        nb_worker=cpu_count(),
        results={"Tem_av": "xoutput_dict.Tem_av.result"},
        # Mean torque of each variant: a v2 run with FEMM 5.0 (non-regression), none in open circuit
        references=[
            Reference(
                name="Tem_av",
                value=[360.6, 0],
                rtol=0.02,
                atol=1,
                source="v2 run, FEMM 5.0",
                fidelity="full",
            ),
            Reference(
                name="Tem_av",
                value=[361.9, 0],
                rtol=0.02,
                atol=1,
                source="v2 run, FEMM 5.0",
                fidelity="fast",
            ),
        ],
        # Fewer time steps at the fidelity "fast"
        fast={"input": {"Nt_tot": 32}},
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
    # Wait for the button, then run the two variants
    mo.stop(not run_button.value, mo.md("Choose the fidelity and press **Run FEMM**."))
    result = use_case(fidelity=fidelity.value)
    out = result.get_output("load")
    out_open = result.get_output("open circuit")
    return out, out_open


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## A first plot

    A plot command takes the axis to plot along; titles, labels and legends come from the field. `dict_2D` and
    `dict_3D` hold the fonts and colors of the configuration.
    """)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the torque over time
    figure(out.mag.Tem.plot_2D_Data, "time", **dict_2D)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the airgap flux density along the airgap (both components)
    figure(out.mag.B.plot_2D_Data, "angle", **dict_2D)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Periods, components and slices

    The fields are stored on their smallest period and rebuilt on the whole axis; `[smallestperiod]` plots that period.
    A `VectorField` plots each component, or those of `component_list`. A field along one axis is sliced along the
    others: at the first value by default, or at the values given (`"angle=90{°}"`, indices `"time[0,10,20]"`).
    """)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the torque over its smallest period
    figure(out.mag.Tem.plot_2D_Data, "time[smallestperiod]", **dict_2D)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the radial flux density over time at the angle 90 deg
    figure(
        out.mag.B.plot_2D_Data,
        "time",
        "angle=90{°}",
        component_list=["radial"],
        **dict_2D,
    )
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the radial flux density along the airgap at three time steps
    figure(
        out.mag.B.plot_2D_Data,
        "angle",
        "time[0,10,20]",
        component_list=["radial"],
        **dict_2D,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Spectra

    The spectrum of a field defined over time or space is plotted along the frequencies (`freqs`) or the wavenumbers:
    the Fourier transform is done by the field. Intervals select a range; the main harmonics are labelled
    (`is_auto_ticks=False` to remove the labels).
    """)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the spectrum of the radial flux density over time
    figure(out.mag.B.plot_2D_Data, "freqs", component_list=["radial"], **dict_2D)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the spectrum of the radial flux density along the airgap, its labels removed
    figure(
        out.mag.B.plot_2D_Data,
        "wavenumber=[0,200]",
        is_auto_ticks=False,
        component_list=["radial"],
        **dict_2D,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Units and normalizations

    An axis is normalized with `->` (`freqs->elec_order`: the frequencies in electrical orders) and converted with
    braces (`angle{°}`); the field is converted with `unit`: the flux of the windings in maxwells (1 Wb = 1e8 Mx), the
    flux density in gauss (1 T = 1e4 G).
    """)
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the spectrum of the radial flux density in electrical orders
    figure(
        out.mag.B.plot_2D_Data,
        "freqs->elec_order",
        component_list=["radial"],
        **dict_2D,
    )
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the flux of the stator winding of each phase, in maxwells
    figure(
        out.mag.Phi_wind["Stator-0"].plot_2D_Data,
        "time",
        "phase[]",
        unit="Mx",
        **dict_2D,
    )
    return


@app.cell
def _(dict_2D, figure, out):
    # Plot the radial flux density along the airgap in degrees, in gauss
    figure(
        out.mag.B.plot_2D_Data,
        "angle{°}",
        component_list=["radial"],
        unit="G",
        **dict_2D,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Compare fields

    `data_list` adds other fields to the plot, each on its own discretization: here the flux density under load and in
    open circuit, over time and in frequency.
    """)
    return


@app.cell
def _(dict_2D, figure, out, out_open):
    # Compare the radial flux density under load and in open circuit
    figure(
        out.mag.B.plot_2D_Data,
        "time",
        component_list=["radial"],
        data_list=[out_open.mag.B],
        legend_list=["Load", "Open circuit"],
        **dict_2D,
    )
    return


@app.cell
def _(dict_2D, figure, out, out_open):
    # Compare their spectra below 1 kHz
    figure(
        out.mag.B.plot_2D_Data,
        "freqs<1000",
        component_list=["radial"],
        data_list=[out_open.mag.B],
        legend_list=["Load", "Open circuit"],
        **dict_2D,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3D plots

    A field along two axes: a surface, or its view from above (`is_2D_view=True`), on the whole axes (rebuilt from the
    periodicities) or on one period; a 2D spectrum (frequencies and wavenumbers) as stems or from above. Every field of
    two axes plots the same way: the airgap surface force of the force model below.
    """)
    return


@app.cell
def _(dict_3D, figure, out):
    # Plot the radial flux density as a surface over time and angle
    figure(
        out.mag.B.plot_3D_Data, "time", "angle{°}", component_list=["radial"], **dict_3D
    )
    return


@app.cell
def _(dict_3D, figure, out):
    # Plot it from above, over one period of time and angle
    figure(
        out.mag.B.plot_3D_Data,
        "time[smallestperiod]",
        "angle[smallestperiod]{°}",
        component_list=["radial"],
        is_2D_view=True,
        **dict_3D,
    )
    return


@app.cell
def _(dict_3D, figure, out):
    # Plot the 2D spectrum of the radial flux density (electrical orders, space orders)
    figure(
        out.mag.B.plot_3D_Data,
        "freqs->elec_order=[0,10]",
        "wavenumber->space_order=[-10,10]",
        N_stem=50,
        component_list=["radial"],
        **dict_3D,
    )
    return


@app.cell
def _(dict_3D, figure, out):
    # Plot the 2D spectrum of the radial airgap surface force from above
    figure(
        out.force.AGSF.plot_3D_Data,
        "freqs->elec_order=[0,10]",
        "wavenumber->space_order=[-10,10]",
        N_stem=50,
        component_list=["radial"],
        is_2D_view=True,
        **dict_3D,
    )
    return


@app.cell
def test_plots(use_case):
    # Run the use case at the fidelity "fast" and check its references
    use_case(fidelity="fast").check()
    return


if __name__ == "__main__":
    app.run()
