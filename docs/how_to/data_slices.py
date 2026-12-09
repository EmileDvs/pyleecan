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
    # Extract slices of a field

    A field (`DataTime`, `DataFreq`, see `data_create.py`) gives slices of itself along the axes asked, converted to a
    unit, normalized, or as its spectrum, with the same syntax whether it is stored over time and space or over
    frequencies: `get_along`, and `get_FT_along`, `get_magnitude_along`, `get_phase_along` for its Fourier transform.
    They return a dictionary of the values of the axes asked, of the field (by its symbol), and of metadata
    (`axes_list`, `axes_dict_other`) for the plots.

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/data_slices.py`.
    """)
    return


@app.cell
def _():
    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan.scidatatool import DataLinspace, DataTime

    return DataLinspace, DataTime, np, plt


@app.cell
def _(DataLinspace, DataTime, np):
    # Define a wave of 50 Hz and 3 periods along the circumference, over one period and the circumference
    f = 50  # Frequency [Hz]
    Time = DataLinspace(
        name="time", unit="s", initial=0, final=1 / f, number=10, include_endpoint=False
    )
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi,
        number=20,
        include_endpoint=False,
    )
    ta, at = np.meshgrid(Time.get_values(), Angle.get_values())
    Field = DataTime(
        name="Example field",
        symbol="X",
        axes=[Angle, Time],
        values=5 * np.cos(2 * np.pi * f * ta + 3 * at),
    )
    return Angle, Field, Time, f


@app.cell
def _(Field, plt):
    # Extract the field along the angle (in degrees) at t = 0.01 s, and plot it
    results = Field.get_along("time=0.01", "angle{°}")
    fig_slice, ax_slice = plt.subplots()
    ax_slice.plot(results["angle"], results["X"])
    ax_slice.set_xlabel("Angle [°]")
    ax_slice.set_ylabel(f"${Field.symbol}$ [{Field.unit}]")
    ax_slice.set_title(f"{Field.name} along the angle at t = 0.01 s")
    fig_slice
    return (results,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The syntax of the axes asked

    - unit: `"time{ms}"`;
    - indices: `"time[0]"`, `"time[-1]"`, `"time[0,3,6]"`, `"time[0:5]"`;
    - values: `"time=5"`, `"angle=[0,pi/2]"` (an interval), `"angle>pi"`;
    - reductions: `"time=sum"`, `"time=rss"` (root sum square), `"time=mean"`, `"time=rms"`, `"time=integrate"`;
    - periods: `"time[oneperiod]"`, `"time[antiperiod]"`, `"time[smallestperiod]"`;
    - interpolation on values given: `"time=axis_data"` with `axis_data={"time": values}`;
    - normalization: `"freqs->elec_order"`.

    The unit is added to any of them (`"angle[-1]{°}"`). An axis of the field not asked is sliced at its first value.
    """)
    return


@app.cell
def _(Field, np, plt, results):
    # Extract the field at the first time (default), and at the last one interpolated on 100 angles
    angle_data = np.linspace(0, 360, 100, endpoint=False)
    results_first = Field.get_along("angle{°}")
    results_last = Field.get_along(
        "time[-1]", "angle=axis_data{°}", axis_data={"angle": angle_data}
    )

    # Plot the three slices
    fig_slices, ax_slices = plt.subplots()
    for result, label in (
        (results, "t = 0.01 s"),
        (results_first, "t[0]"),
        (results_last, "t[-1], interpolated"),
    ):
        ax_slices.plot(result["angle"], result["X"], label=label)
    ax_slices.set_xlabel("Angle [°]")
    ax_slices.set_ylabel(f"${Field.symbol}$ [{Field.unit}]")
    ax_slices.legend()
    fig_slices
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Spectra

    `get_FT_along` gives the complex Fourier transform, `get_magnitude_along` its magnitude, `get_phase_along` its phase,
    along the axes of the Fourier domain: `"freqs"` for `"time"`, `"wavenumber"` for `"angle"`; the values are the peak
    amplitudes (the numpy FFT by default).
    """)
    return


@app.cell
def _(Field, plt):
    # Extract the magnitude of the spectrum over time, for the positive frequencies
    results_fft = Field.get_magnitude_along("freqs>0")
    fig_fft, ax_fft = plt.subplots()
    ax_fft.bar(results_fft["freqs"], results_fft["X"], width=10)
    ax_fft.set_xlabel("Frequency [Hz]")
    ax_fft.set_ylabel(rf"$|\hat{{{Field.symbol}}}|$ [{Field.unit}]")
    fig_fft
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Normalizations

    The field is divided by its reference (`normalizations["ref"]`) with `is_norm=True` (dB and dBA are referred to it
    too, 1 by default); an axis is normalized by the name of its normalization (`"freqs->elec_order"`: the frequencies
    over the one of the order 1). The normalizations can be added after the creation of the field: below on copies, the
    objects of a cell being read by the others.
    """)
    return


@app.cell
def _(Angle, DataTime, Field, Time, f, plt):
    # Copy the axes and the field with their normalizations: the field over 0.8, the electrical order of 50 Hz
    Time_norm = Time.model_copy(deep=True)
    Time_norm.normalizations = {"elec_order": f}  # The setter converts the number
    Field_norm = DataTime(
        name=Field.name,
        symbol=Field.symbol,
        axes=[Angle, Time_norm],
        values=Field.values,
        normalizations={"ref": 0.8},
    )

    # Extract the normalized magnitude in electrical orders
    results_norm = Field_norm.get_magnitude_along(
        "freqs->elec_order=[0,10]", is_norm=True
    )
    fig_norm, ax_norm = plt.subplots()
    ax_norm.bar(results_norm["freqs"], results_norm["X"], width=0.2)
    ax_norm.set_xlabel("Electrical order")
    ax_norm.set_ylabel(rf"$|\hat{{{Field.symbol}}}| / {{{Field.symbol}}}_{{ref}}$")
    fig_norm
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## What `get_along` does

    It reads the axes asked; computes them (`comp_axes`: the whole axis rebuilt from its periodicities, the axes over time
    and space of a field stored in frequency, converted, interpolated on the values asked); gets the values of the field
    (its anti-period rebuilt for a Fourier transform), their inverse Fourier transform if the field is stored in
    frequency, the slices over time and space, the Fourier transform if asked and its slices; rebuilds the field from
    its periodicities, interpolates it on the values asked, converts it (unit, normalizations); and returns the
    dictionary.
    """)
    return


@app.cell
def test_slices(DataTime, Field, Time, np):
    # The slice at t = 0.01 s (half a period): -5 cos(3 angle)
    results_test = Field.get_along("time=0.01", "angle")
    assert np.allclose(results_test["X"], -5 * np.cos(3 * results_test["angle"]))

    # The magnitude at 50 Hz is the amplitude 5 (whatever the angle of the slice)
    spectrum = Field.get_magnitude_along("freqs>0")
    assert np.isclose(spectrum["X"][np.argmin(abs(spectrum["freqs"] - 50))], 5)

    # Normalized by 0.8 at the electrical order 1 (50 Hz): 6.25
    Time_test = Time.model_copy(deep=True)
    Time_test.normalizations = {"elec_order": 50}  # The setter converts the number
    field_test = DataTime(
        name="f",
        symbol="X",
        axes=[Field.axes[0], Time_test],
        values=Field.values,
        normalizations={"ref": 0.8},
    )
    normalized = field_test.get_magnitude_along(
        "freqs->elec_order=[0,10]", is_norm=True
    )
    assert np.isclose(normalized["X"][np.argmin(abs(normalized["freqs"] - 1))], 5 / 0.8)
    return


if __name__ == "__main__":
    app.run()
