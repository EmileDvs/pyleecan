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
    # Create data objects

    The fields of pyleecan (airgap flux density, torque, forces...) are data objects (`pyleecan.scidatatool`, from the
    SciDataTool project): a field holds its values with its axes, units and normalizations, so that its slices, spectra
    and plots are one command whatever the domain it is stored in (`data_slices.py`, `data_plot.py`). This notebook
    builds them.

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/data_create.py`.
    """)
    return


@app.cell
def _():
    import numpy as np

    from pyleecan.scidatatool import (
        Data1D,
        DataFreq,
        DataLinspace,
        DataPattern,
        DataTime,
        VectorField,
    )

    return Data1D, DataFreq, DataLinspace, DataPattern, DataTime, VectorField, np


@app.cell(hide_code=True)
def _(mo):
    mo.image(src=mo.notebook_dir() / "images" / "UML_Data_Object.png", width=450)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Axes and fields

    An axis is a `Data1D` (its values), or a `DataLinspace` when its values are evenly spaced; a field is a `DataTime`
    (stored over time or space) or a `DataFreq` (stored over frequencies or wavenumbers), its values an array of one
    dimension per axis. Their attributes:

    - `values`: a numpy array (squeezed; a field checks that its dimensions match its axes);
    - `axes`: a list of axes;
    - `name`: a short description (the label of an axis, the title of a plot);
    - `symbol`: the symbol of the field, in LaTeX (the label of a plot);
    - `unit`: among `dimless, m, rad, °, g, s, min, h, Hz, rpm, degC, A, J, W, N, C, T, G, V, F, H, Ohm, At, Wb, Mx`, with
      a prefix (`k, h, da, d, c, m`...) and composed (`mm/s^2`).
    """)
    return


@app.cell
def _(Data1D, DataTime, np):
    # Define an axis of 10 times, and a field over it
    time = np.linspace(0, 10, 10, endpoint=False)
    Time = Data1D(name="time", unit="s", values=time)
    Field = DataTime(
        name="Example field",
        symbol="X",
        unit="dimless",
        axes=[Time],
        values=np.ones(10),
    )
    Field.get_along("time")
    return Time, time


@app.cell
def _(DataLinspace, np):
    # Define an axis of evenly spaced values by its bounds and number (3 of initial, final, step, number)
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi,
        number=20,
        include_endpoint=False,
    )
    Angle.get_values()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Periodicities

    A field periodic ($f(t + T) = f(t)$) or anti-periodic ($f(t + T) = -f(t)$) along an axis is stored on one period:
    the axis holds its `symmetries` (`{"period": n}` or `{"antiperiod": n}`, the number of periods of the whole axis),
    and rebuilds the whole axis (`get_values()`) or gives one period (`get_values(is_oneperiod=True)`). One sample
    repeated needs the distance between the periods (`"delta"`).
    """)
    return


@app.cell
def _(DataLinspace):
    # Define 5 times of one period, the whole axis of 6 periods
    Time_periodic = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=5,
        number=5,
        include_endpoint=False,
        symmetries={"period": 6},
    )
    Time_periodic.get_values(is_oneperiod=True), Time_periodic.get_values()
    return


@app.cell
def _(DataLinspace):
    # Define one time repeated 6 times, 3 s apart
    Time_one = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=0,
        number=1,
        include_endpoint=False,
        symmetries={"period": 6, "delta": 3},
    )
    Time_one.get_values()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Patterns

    A field whose slices repeat (the slices of a skewed rotor: the same angle in several slices) is stored on its unique
    slices (`DataPattern`): the axis holds the unique values, the whole axis (`values_whole`) and the index of the
    unique slice of each value (`rebuild_indices`); `is_step` says whether the slices are steps or continuous.
    """)
    return


@app.cell
def _(DataPattern, np):
    # Define 11 positions along z from 4 unique slices
    Slices = DataPattern(
        name="z",
        unit="m",
        values=np.array([-5, -3, -1, 0]),
        values_whole=np.array([-5, -3, -3, -1, -1, 0, 1, 1, 3, 3, 5]),
        unique_indices=[0, 1, 3, 5],
        rebuild_indices=[0, 1, 1, 2, 2, 3, 2, 2, 1, 1, 0],
        is_step=True,
    )
    Slices.get_values(is_pattern=True), Slices.get_values()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Frequency domain

    A field stored as its spectrum (`DataFreq`): the axes are frequencies (`"freqs"`, back to `"time"`) or wavenumbers
    (`"wavenumber"`, back to `"angle"`), the values the complex peak amplitudes on the positive frequencies. A field goes
    from one domain to the other with `freq_to_time` and `time_to_freq`.
    """)
    return


@app.cell
def _(Data1D, DataFreq, np):
    # Define the spectrum of a signal of 50 Hz: 3 - 5j (peak), that is 3 cos(wt) + 5 sin(wt)
    Freqs = Data1D(name="freqs", unit="Hz", values=np.array([0, 50, 100]))
    Field_FT = DataFreq(
        name="Example fft field",
        symbol="X_FT",
        axes=[Freqs],
        values=np.array([0, 3 - 5j, 0]),
        unit="m",
    )

    # Go back to time
    Field_FT.freq_to_time().get_along("time")
    return (Field_FT,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Normalizations

    The `normalizations` of a field or an axis (a dictionary) give other units on demand: `"ref"` for the field
    (`{"ref": 0.8}`: the field divided by 0.8), the name of a normalized unit for an axis (`{"elec_order": 60}`), or a
    unit of your own (`{"my_unit": 154}`); a number is a reference (`NormRef`), an array of the size of the axis a vector
    (`NormVector`). They are used when the data are extracted (`"time->elec_order"`, see `data_slices.py`).
    """)
    return


@app.cell
def _(Data1D, DataTime, np, time):
    # Define an axis normalized in electrical orders, and a field normalized by 10 and 0.5
    Time_norm = Data1D(
        name="time", unit="s", values=time, normalizations={"elec_order": 3}
    )
    Field_norm = DataTime(
        name="Example field",
        symbol="X",
        axes=[Time_norm],
        values=np.ones(10),
        normalizations={"ref": 10, "my_norm": 0.5},
    )
    Field_norm.normalizations
    return (Field_norm,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Components and vector fields

    The components of a field (the phases of a winding) are an axis of strings (`is_components=True`: no computation on
    its values). A vector field (`VectorField`) holds the fields of its components: `"comp_x"`, `"comp_y"`, `"comp_z"`,
    or `"radial"`, `"tangential"`, `"axial"`; it gives them in cartesian or cylindrical coordinates.
    """)
    return


@app.cell
def _(Data1D, DataTime, Time, VectorField, np):
    # Define a field of three phases
    Phases = Data1D(
        name="phases",
        unit="",
        values=["Phase A", "Phase B", "Phase C"],
        is_components=True,
    )
    Field_phases = DataTime(
        name="Example phase field",
        symbol="X",
        axes=[Phases, Time],
        values=np.array([np.ones(10), 5 * np.ones(10), 10 * np.ones(10)]),
    )

    # Define a vector field of three components over time
    VectField = VectorField(
        name="Example vector field",
        symbol="X",
        components={
            name: DataTime(
                name=f"Example field {name}",
                symbol=f"X_{name}",
                axes=[Time],
                values=value * np.ones(10),
            )
            for name, value in (("comp_x", 1), ("comp_y", 5), ("comp_z", 10))
        },
    )
    (
        Field_phases.get_along("phases[]", "time[0]")["X"],
        VectField.get_xyz_along("time[0]"),
    )
    return


@app.cell
def test_data_objects(Data1D, DataFreq, DataLinspace, DataPattern, DataTime, np):
    # Rebuild a periodic axis and a pattern, go back to time from a spectrum, convert the normalizations given as numbers
    periodic = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=5,
        number=5,
        include_endpoint=False,
        symmetries={"period": 6},
    )
    assert np.array_equal(periodic.get_values(), np.arange(30))
    pattern = DataPattern(
        name="z",
        unit="m",
        values=np.array([-5, -3, -1, 0]),
        values_whole=np.array([-5, -3, -3, -1, -1, 0, 1, 1, 3, 3, 5]),
        rebuild_indices=[0, 1, 1, 2, 2, 3, 2, 2, 1, 1, 0],
    )
    assert pattern.get_values().size == 11
    spectrum = DataFreq(
        name="f",
        symbol="X",
        axes=[Data1D(name="freqs", unit="Hz", values=np.array([0, 50, 100]))],
        values=np.array([0, 3 - 5j, 0]),
    )
    assert np.allclose(spectrum.freq_to_time().get_along("time")["X"], [3, 5, -3, -5])
    axis = Data1D(name="time", unit="s", values=np.arange(3.0))
    field = DataTime(
        name="f", symbol="X", axes=[axis], values=np.ones(3), normalizations={"ref": 10}
    )
    assert field.normalizations["ref"].ref == 10
    return


if __name__ == "__main__":
    app.run()
