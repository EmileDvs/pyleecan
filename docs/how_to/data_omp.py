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
    # Recover a signal from a few samples (OMP)

    A signal known at a few times only (computed or measured), whose spectrum is sparse (a few harmonics), is recovered
    on all the times by the **Orthogonal Matching Pursuit**: `DataND.orthogonal_mp` (scikit-learn, the extra `omp`).

    A real signal is a sum of cosines, $x(t) = \sum_k a_k \cos(2 \pi f_k t + \phi_k)$, that is
    $x(t) = \sum_k a^{\cos}_k \cos(2 \pi f_k t) + \sum_k a^{\sin}_k \sin(2 \pi f_k t)$ with
    $a^{\cos}_k = a_k \cos \phi_k$ and $a^{\sin}_k = -a_k \sin \phi_k$. Its samples $y \in R^m$ are then $y = A x$, $A$ the
    dictionary of the cosines and sines (the DCT and DST matrices) at the times known and $x \in R^n$ ($m \ll n$) their
    coefficients: an underdetermined system, which OMP solves by choosing the fewest non zero coefficients (`n_coefs`,
    10 % of $m$ by default), one column of the dictionary (an atom) after the other.

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/data_omp.py`.
    """)


@app.cell
def _():
    import matplotlib.pyplot as plt
    import numpy as np
    import scipy.fft as spfft

    from pyleecan.scidatatool import Data1D, DataTime

    def figure(plot, *args, **kwargs):
        """Figure of a plot method of a field (drawn, not shown in a window)."""
        plot(*args, is_show_fig=False, **kwargs)
        return plt.gcf()

    return Data1D, DataTime, figure, np, spfft


@app.cell
def _(Data1D, DataTime, np):
    # Define a signal of 2 cosines on 100 times, and keep 30 of its samples, drawn at random
    n = 100
    t = np.linspace(0, 1, n, endpoint=False)
    rng = np.random.default_rng(0)  # Seed: the same samples at each run
    M = np.sort(rng.choice(n, 30, replace=False))
    signal = np.cos(2 * np.pi * 4 * t + 0.2) + 0.5 * np.cos(2 * np.pi * 10 * t + 2)

    # Build the fields of the whole signal and of its samples
    Time = Data1D(name="time", unit="s", values=t)
    Signal = DataTime(
        name="Full signal",
        symbol="B_r",
        unit="dimless",
        axes=[Time],
        values=signal,
        is_real=True,
    )
    Signal_under = DataTime(
        name="Undersampled",
        symbol="B_r",
        unit="dimless",
        axes=[Data1D(name="time", unit="s", values=t[M])],
        values=signal[M],
        is_real=True,
    )
    return Signal, Signal_under, Time, n, t


@app.cell
def _(Signal, Signal_under, figure):
    # Plot the signal and its samples
    figure(
        Signal.plot_2D_Data, "time", data_list=[Signal_under], linestyles=["-", "--"]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Recover the signal

    From the samples only, with 3 atoms then 4: the two cosines need two cosines and two sines, so 3 atoms miss the
    smaller harmonic and 4 recover the signal exactly.
    """)


@app.cell
def _(Signal, Signal_under, Time, figure):
    # Recover the signal with 3 atoms
    Signal_3 = Signal_under.orthogonal_mp(Time, n_coefs=3)
    Signal_3.name = "OMP, 3 atoms"
    figure(
        Signal.plot_2D_Data,
        "time",
        data_list=[Signal_3, Signal_under],
        linestyles=["-", ":", "--"],
    )


@app.cell
def _(Signal, Signal_under, Time, figure):
    # Recover the signal with 4 atoms, and compare the spectra
    Signal_4 = Signal_under.orthogonal_mp(Time, n_coefs=4)
    Signal_4.name = "OMP, 4 atoms"
    figure(Signal.plot_2D_Data, "freqs", data_list=[Signal_4], is_auto_range=False)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The dictionary

    The atoms are the columns of the DCT matrix (cosines) and of the DST matrix (sines) on the whole times; the
    dictionary is their concatenation. One atom of each:
    """)


@app.cell
def _(Data1D, DataTime, figure, n, np, spfft, t):
    # Compute the DCT and DST matrices on the whole times, and their concatenation
    DCT = spfft.idct(np.identity(n), type=2, norm="ortho", axis=0)
    DST = 2 / np.sqrt(2 * n) * np.sin(2 * np.pi * np.outer(0.5 * np.arange(n), t))
    dictionary = np.concatenate([DCT, DST], axis=1)

    # Plot the third atom of each
    sample = Data1D(name="time", values=np.arange(n))
    atom_cos = DataTime(
        name="Atom of the DCT", symbol="A", axes=[sample], values=DCT[:, 2]
    )
    atom_sin = DataTime(
        name="Atom of the DST", symbol="A", axes=[sample], values=DST[:, 2]
    )
    (
        figure(
            atom_cos.plot_2D_Data,
            "time",
            data_list=[atom_sin],
            legend_list=["DCT", "DST"],
        ),
        dictionary.shape,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Several signals at once

    Signals sharing their sparse spectrum ($y_i = A x_i$, jointly sparse $x_i$) are recovered by one OMP on the columns of
    $Y = A X$: a field over time and angle, known at half of its times, recovered for all its angles.
    """)


@app.cell
def _(Data1D, DataTime, figure, n, np):
    # Define a field over time and angle, and keep half of its times
    def f_2d(time, angle):
        return 2 * np.cos(6 * 2 * np.pi * time + 20 * angle / 360) + np.cos(
            10 * 2 * np.pi * time + 40 * angle / 360
        )

    time = np.linspace(0, 1, n, endpoint=False)
    angle = np.linspace(0, 40, 40, endpoint=False)
    M_2d = np.sort(np.random.default_rng(1).choice(n, n // 2, replace=False))
    Time_2d = Data1D(name="time", unit="s", values=time)
    Angle_2d = Data1D(name="angle", unit="°", values=angle)
    Field = DataTime(
        name="Field",
        symbol="X",
        unit="dimless",
        axes=[Time_2d, Angle_2d],
        values=f_2d(*np.meshgrid(time, angle)).T,
    )
    Field_under = DataTime(
        name="Field under",
        symbol="X",
        unit="dimless",
        axes=[Data1D(name="time", unit="s", values=time[M_2d]), Angle_2d],
        values=f_2d(*np.meshgrid(time[M_2d], angle)).T,
    )

    # Recover it on all the times (precompute=True: faster on large fields), and plot it
    Field_recover = Field_under.orthogonal_mp(Time_2d, precompute=True)
    figure(
        Field.plot_2D_Data,
        "time",
        data_list=[Field_under, Field_recover],
        linestyles=["-", ":", "--"],
        legend_list=["Full samples", "Undersampled", "OMP"],
    )
    return (Field_recover,)


@app.cell
def _(Field_recover, figure):
    # Plot the recovered field over time and angle
    figure(Field_recover.plot_3D_Data, "time", "angle", is_2D_view=True)


@app.cell
def test_recovery(Signal, Signal_under, Time, np):
    # Two cosines from 30 samples: exact with 4 atoms, the smaller harmonic missed with 3
    whole = Signal.get_along("time")["B_r"]
    error_4 = np.abs(
        Signal_under.orthogonal_mp(Time, n_coefs=4).get_along("time")["B_r"] - whole
    ).max()
    error_3 = np.abs(
        Signal_under.orthogonal_mp(Time, n_coefs=3).get_along("time")["B_r"] - whole
    ).max()
    assert error_4 < 1e-9
    assert error_3 > 0.01


if __name__ == "__main__":
    app.run()
