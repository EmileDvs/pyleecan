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
    # Plot a field

    The fields (`DataTime`, `DataFreq`, `VectorField`) plot themselves along the axes asked, with the syntax of their
    slices (`data_slices.py`): `plot_2D_Data` along one axis, `plot_3D_Data` along two; the titles, labels and legends
    come from the field. On an analytical field, a wave of 50 Hz and 3 periods along the circumference plus a pulsation
    of 100 Hz (the plots of the fields of a simulation: `../getting_started/03_plots.py`).

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/data_plot.py`.
    """)
    return


@app.cell
def _():
    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan.scidatatool import DataLinspace, DataPattern, DataTime, VectorField

    def figure(plot, *args, **kwargs):
        """Figure of a plot method of a field (drawn, not shown in a window)."""
        plot(*args, is_show_fig=False, **kwargs)
        return plt.gcf()

    return DataLinspace, DataPattern, DataTime, VectorField, figure, np


@app.cell
def _(DataLinspace, DataTime, np):
    # Time over one period of 50 Hz (10 periods in the whole axis), angle over 1/3 of the circumference (3 periods)
    Time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=1 / 50,
        number=100,
        include_endpoint=False,
        symmetries={"period": 10},
        normalizations={"elec_order": 50},
    )
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi,
        include_endpoint=False,
        number=3000,
    )
    Angle_periodic = Angle.get_axis_periodic(3)

    # Define the field on the smallest periods: the wave and the pulsation [m]
    angle, time = np.meshgrid(
        Angle_periodic.get_values(is_smallestperiod=True),
        Time.get_values(is_smallestperiod=True),
    )
    Field = DataTime(
        name="Example field",
        symbol="Z",
        unit="m",
        axes=[Time, Angle_periodic],
        values=5 * np.cos(2 * np.pi * 50 * time + 3 * angle)
        + 10 * np.cos(2 * np.pi * 100 * time),
    )

    # Define a second field, the wave only, opposite and of amplitude 10 [m]
    Field2 = DataTime(
        name="Second component",
        symbol="Z2",
        unit="m",
        axes=[Time, Angle_periodic],
        values=-10 * np.cos(2 * np.pi * 50 * time + 3 * angle),
    )
    return Field, Field2


@app.cell
def _(Field, figure):
    # Plot the field along time (at the first angle)
    figure(Field.plot_2D_Data, "time")
    return


@app.cell
def _(Field, figure):
    # Plot it along the angle, in degrees (at the first time)
    figure(Field.plot_2D_Data, "angle{°}")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Periods, components and slices

    The field is stored on its smallest periods and plotted on the whole axes, or on one period (`[smallestperiod]`,
    `[oneperiod]`). A `VectorField` plots each of its components, or the ones of `component_list`. The other axes are
    sliced at their first value, or at the values asked.
    """)
    return


@app.cell
def _(Field, figure):
    # Plot the field over its smallest period of time
    figure(Field.plot_2D_Data, "time[smallestperiod]")
    return


@app.cell
def _(Field, Field2, VectorField, figure):
    # Plot both components of a vector field over time
    Vecfield = VectorField(components={"comp_x": Field, "comp_y": Field2})
    figure(Vecfield.plot_2D_Data, "time")
    return


@app.cell
def _(Field, figure):
    # Plot the field over time at three angles
    figure(Field.plot_2D_Data, "time", "angle[0,100,200]{°}")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Spectra, units and normalizations

    The spectrum is plotted along the frequencies or wavenumbers, its main harmonics labelled (`is_auto_ticks=False` to
    remove them), the frequencies in electrical orders with the normalization of the time axis (`freqs->elec_order`);
    `unit` converts the field, braces an axis (`time{ms}`).
    """)
    return


@app.cell
def _(Field, figure):
    # Plot the spectrum over time: 5 m at 50 Hz, 10 m at 100 Hz
    figure(Field.plot_2D_Data, "freqs")
    return


@app.cell
def _(Field, figure):
    # Plot the spectrum along the circumference, its labels removed
    figure(Field.plot_2D_Data, "wavenumber", is_auto_ticks=False)
    return


@app.cell
def _(Field, figure):
    # Plot the spectrum in electrical orders
    figure(Field.plot_2D_Data, "freqs->elec_order")
    return


@app.cell
def _(Field, figure):
    # Plot the field in mm over time in ms
    figure(Field.plot_2D_Data, "time{ms}", unit="mm")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Compare fields

    `data_list` adds other fields to the plot, each one on its own discretization:
    """)
    return


@app.cell
def _(Field, Field2, figure):
    # Compare the spectra of both fields
    figure(
        Field.plot_2D_Data,
        "freqs",
        data_list=[Field2],
        legend_list=["first field", "second field"],
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3D plots

    A surface along two axes, or its view from above (`is_2D_view=True`), on the whole axes or one period; the 2D
    spectrum (frequencies and wavenumbers) as stems, or from above (`is_same_size=True`: squares of the same size).
    """)
    return


@app.cell
def _(Field, figure):
    # Plot the field over time and angle from above
    figure(Field.plot_3D_Data, "time", "angle{°}", is_2D_view=True)
    return


@app.cell
def _(Field, figure):
    # Plot its 2D spectrum as stems
    figure(Field.plot_3D_Data, "freqs->elec_order", "wavenumber", N_stem=2)
    return


@app.cell
def _(Field, figure):
    # Plot its 2D spectrum from above, the squares of the same size
    figure(
        Field.plot_3D_Data,
        "freqs->elec_order",
        "wavenumber",
        is_2D_view=True,
        is_same_size=True,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Pattern axes

    A field over a pattern axis (`DataPattern`, see `data_create.py`) plots the same way, in steps (`is_step=True`) or
    continuous between its values:
    """)
    return


@app.cell
def _(DataPattern, DataTime, figure, np):
    # Define a field of 3 values over 10 positions in steps, and plot it
    Slices_step = DataPattern(
        name="z",
        unit="m",
        values=np.array([-1, -3, -5]),
        values_whole=np.array([-5, -3, -3, -1, -1, 1, 1, 3, 3, 5]),
        unique_indices=[4, 2, 0],
        rebuild_indices=[2, 2, 1, 1, 0, 0, 1, 1, 2, 2],
        is_step=True,
    )
    Field_step = DataTime(
        name="field", symbol="X", axes=[Slices_step], values=np.array([30, 20, 10])
    )
    figure(Field_step.plot_2D_Data, "z")
    return


@app.cell
def _(DataPattern, DataTime, figure, np):
    # Define a field of 3 values over 5 positions, continuous, and plot it
    Slices_continuous = DataPattern(
        name="z",
        unit="m",
        values=np.array([0, -2, -4]),
        values_whole=np.array([-4, -2, 0, 2, 4]),
        unique_indices=[2, 1, 0],
        rebuild_indices=[2, 1, 0, 1, 2],
        is_step=False,
    )
    Field_continuous = DataTime(
        name="field",
        symbol="X",
        axes=[Slices_continuous],
        values=np.array([30, 20, 10]),
    )
    figure(Field_continuous.plot_2D_Data, "z")
    return


@app.cell
def test_plots(Field, figure, np):
    # The spectrum plotted holds the two harmonics, and the field rebuilt on the whole time axis (10 periods)
    spectrum = Field.get_magnitude_along("freqs")
    for frequency, amplitude in ((50, 5), (100, 10)):
        assert np.isclose(
            spectrum["Z"][np.argmin(abs(spectrum["freqs"] - frequency))], amplitude
        )
    fig = figure(Field.plot_2D_Data, "time")
    assert len(fig.axes[0].lines[0].get_xdata()) == 1000
    return


if __name__ == "__main__":
    app.run()
