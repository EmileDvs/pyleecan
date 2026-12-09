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
    # Demagnetization of the magnets

    A magnet under a field opposing its magnetization loses polarization. Along the straight part of its
    demagnetization curve the loss is reversible: the polarization comes back when the field falls. Beyond the
    **knee** of the curve it is not: the magnet recoils on a line parallel to its straight part, from the worst point
    it reached, with a lower remanent flux density. The knee moves towards zero field when the temperature rises (the
    intrinsic coercivity of NdFeB falls by about 0.5 %/K): the worst cases are a hot machine under a large current on
    the d axis, its peak current or its maximum defluxing.

    `OutMag.comp_demagnetization` checks the magnets of a simulation of FEMM (or `MagFEMM(is_comp_demag=True)`, after
    the run) with two indicators:

    - the **demagnetized area**, the area of the magnets whose field went beyond the knee, over their whole area:
      $\dfrac{S_{demag}}{S_{magnets}}$ (a volume in 3D, the magnets being extruded);
    - the **fall of the remanent flux density**, averaged over the magnets: $1 - \dfrac{\overline{B_r'}}{B_r}$, $B_r'$
      the remanent flux density of each element after the load.

    Here the **Toyota Prius** with magnets of the grades N42SH and N42UH, at 120 °C, at its peak current and at its
    maximum defluxing.

    Run it from the terminal with `uv run --group notebook marimo edit docs/explanation/demagnetization.py`.
    """)
    return


@app.cell
def _(mo):
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine, load_material
    from pyleecan.interfaces.pyvista.pv_plotter_pyleecan import pv_plotter_pyleecan
    from pyleecan.magnetics import MagFEMM
    from pyleecan.mesh import SolutionMat
    from pyleecan.simulation import InputCurrent, OPdq
    from pyleecan.use_case import UseCaseSimu

    def scene(plotter, height="450px"):
        """Interactive scene of a PyVista plot of pyleecan (made with is_show_fig=False)."""
        return mo.iframe(pv_plotter_pyleecan.to_html(plotter), height=height)

    return (
        InputCurrent,
        MagFEMM,
        OPdq,
        SolutionMat,
        UseCaseSimu,
        cpu_count,
        load_machine,
        load_material,
        np,
        plt,
        scene,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The demagnetization curve

    A datasheet gives, for each grade, the remanent flux density $B_r$ and the intrinsic coercivity $H_{cj}$ (the field
    cancelling the polarization) at 20 °C, and their temperature coefficients. When the measured curves are not given,
    `MatMagnetics.comp_polarization` builds the curve from them: the straight part
    $J_{lin}(H) = B_r(T) + (\mu_r - 1)\mu_0 H$, and its fall at the knee,

    $$J(H) = \frac{J_{lin}(H)}{1 + \exp\left(\dfrac{-H - H_{cj}(T)}{\delta}\right)}, \qquad B = \mu_0 H + J,$$

    with $H$ the field along the magnetization (negative when it demagnetizes), $\delta$ placing the polarization at
    90 % of its straight part at the knee field $H_k = 0.9\,H_{cj}$ (`Hk_ratio`, the squareness of the curve). The
    grades N42SH and N42UH of the library: the same remanence (1.28 T, -0.12 %/K), an intrinsic coercivity of 1592 and
    1990 kA/m at 20 °C, falling by 0.55 %/K.
    """)
    return


@app.cell
def _(mo):
    # Temperature of the curves [degC]
    T_curve = mo.ui.slider(20, 180, step=10, value=120, label="Temperature [°C]")
    T_curve
    return (T_curve,)


@app.cell
def _(T_curve, load_material, np, plt):
    # Field along the magnetization, from 0 to beyond the coercivity of N42UH at 20 degC [A/m]
    H_curve = np.linspace(-2.2e6, 0, 500)
    grades = {name: load_material(name).mag for name in ("N42SH", "N42UH")}

    # Plot the polarization and the flux density of each grade, and their knee fields
    fig_curve, ax_curve = plt.subplots(figsize=(8, 5))
    for (_grade, _material), _color in zip(grades.items(), ("C0", "C1"), strict=True):
        J_curve = _material.comp_polarization(H_curve, T_op=T_curve.value)
        B_curve = 4e-7 * np.pi * H_curve + J_curve
        ax_curve.plot(H_curve / 1e3, J_curve, color=_color, label=f"{_grade}: J")
        ax_curve.plot(H_curve / 1e3, B_curve, "--", color=_color, label=f"{_grade}: B")
        Hk = _material.get_Hk(T_op=T_curve.value)
        ax_curve.axvline(
            -Hk / 1e3,
            color=_color,
            linestyle=":",
            label=f"{_grade}: knee {Hk / 1e3:.0f} kA/m",
        )
    ax_curve.set_xlabel("H along the magnetization [kA/m]")
    ax_curve.set_ylabel("J, B [T]")
    ax_curve.set_ylim(-1.5, 1.5)
    ax_curve.set_title(f"Demagnetization curves at {T_curve.value} °C")
    ax_curve.legend(fontsize=8)
    ax_curve.grid(True)
    fig_curve
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The demagnetizing field in the magnets

    FEMM models a linear magnet, $B = \mu_0 \mu_r H + B_r\,m$: the magnetization direction $m$ of each element is the
    one of $B - \mu_0 \mu_r H$, whatever the shape and the magnetization of the magnets. The **demagnetizing field** of
    an element is the field against it, $H_{demag} = -H \cdot m$ (positive on the load line of a magnet, even at no
    load). An element is demagnetized when its largest demagnetizing field over the time steps exceeds the knee field
    $H_k(T)$; after the load, it recoils from its worst point with the slope $\mu_0\mu_r$, its remanent flux density
    lowered by the polarization lost on the curve:

    $$B_r' = B_r - \big(J_{lin}(-H_{demag,max}) - J(-H_{demag,max})\big).$$

    The simulation: the Prius on 1/8 of its section, its magnets at 120 °C, two operating points at its peak current
    (250 A peak): the current angle of its maximum torque (140°), and the d axis only (maximum defluxing, no torque).
    B and H are kept (`solution_list`), the demagnetization computed after the run (`is_comp_demag`).
    """)
    return


@app.cell
def _(
    InputCurrent, MagFEMM, OPdq, UseCaseSimu, cpu_count, load_machine, load_material, np
):
    # Temperature of the magnets [degC]
    T_mag = 120
    # Peak current of the Prius [Arms]
    I_peak = 250 / np.sqrt(2)

    # The Prius with the magnets of each grade
    machines = []
    for _grade in ("N42SH", "N42UH"):
        _machine = load_machine("Toyota_Prius")
        _machine.name = f"Prius {_grade}"
        _material = load_material(_grade)
        for _hole in _machine.rotor.hole:
            _hole.magnet_0.mat_type = _material
            _hole.magnet_1.mat_type = _material
        machines.append(_machine)

    # Operating points at the peak current: the maximum torque and the maximum defluxing (d axis)
    Phi0 = np.radians(140)  # Current angle of the maximum torque [rad]
    operating_points = {
        "peak torque": {
            "input": {
                "OP": {"Id_ref": I_peak * np.cos(Phi0), "Iq_ref": I_peak * np.sin(Phi0)}
            }
        },
        "maximum defluxing": {"input": {"OP": {"Id_ref": -I_peak, "Iq_ref": 0}}},
    }

    use_case = UseCaseSimu(
        name="Prius_demagnetization",
        machines=machines,
        axes={"operating point": operating_points},
        input=InputCurrent(OP=OPdq(N0=1000), Nt_tot=96, Na_tot=2048),
        # 1/8 of the machine, B and H kept, the demagnetization computed at the temperature of the magnets
        mag=MagFEMM(
            is_periodicity_a=True,
            is_periodicity_t=True,
            T_mag=T_mag,
            solution_list=["B", "H"],
            is_get_meshsolution=True,
            is_comp_demag=True,
        ),
        # Fewer time steps at the fidelity "fast" (2 per period of the rotor frame)
        fast={"simu_changes": {"input": {"Nt_tot": 16}}},
        results={
            "demag_area_ratio": "mag.demag_area_ratio",
            "demag_Brm_loss": "mag.demag_Brm_loss",
            "Tem_av": "mag.Tem_av",
        },
        nb_worker=cpu_count(),
    )
    return T_mag, use_case


@app.cell
def _(mo):
    # Button running FEMM
    run_button = mo.ui.run_button(label="Run FEMM")
    run_button
    return (run_button,)


@app.cell
def _(mo, run_button, use_case):
    # Wait for the button, then run FEMM on the four variants
    mo.stop(not run_button.value, mo.md("Press **Run FEMM**."))
    result = use_case()
    return (result,)


@app.cell
def _(mo, result):
    # Table of the indicators of each variant
    rows = []
    for label in result.variants:
        mag_out = result.get_output(label).mag
        rows.append(
            {
                "Variant": label,
                "Torque [N.m]": round(mag_out.Tem_av, 1),
                "Demagnetized area [%]": round(100 * mag_out.demag_area_ratio, 2),
                "Fall of the remanence [%]": round(100 * mag_out.demag_Brm_loss, 2),
            }
        )
    mo.ui.table(rows, selection=None)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The magnets of N42SH lose some remanence, most at the maximum defluxing, where the field of the stator opposes
    them directly (about 12 % of their area beyond the knee); at the angle of the maximum torque a part of the current
    is on the q axis (under 2 %). N42UH, whose knee is at 806 kA/m at 120 °C (645 kA/m for N42SH), keeps its magnets.
    The fall of the remanence is lower than the demagnetized area: an element just beyond the knee loses a few
    percent of its polarization only. At the fidelity "fast" (2 time steps per period of the rotor frame), the
    demagnetized area is about half: the worst point falls between the time steps.

    The demagnetizing field of the worst variant, its largest value over time, on the magnets (`comp_demagnetization`
    returns the mesh solution of the magnets with `H_{demag}` over time; its maximum is added as a new solution):
    """)
    return


@app.cell
def _(SolutionMat, T_mag, np, result, scene):
    # Variant with the largest demagnetized area
    worst = max(
        result.variants, key=lambda label: result.get_output(label).mag.demag_area_ratio
    )
    worst_output = result.get_output(worst)

    # Mesh solution of the magnets with their demagnetizing field, and its largest value over time [A/m]
    magnets = worst_output.mag.comp_demagnetization(
        machine=worst_output.simu.machine, T_mag=T_mag
    )
    H_demag = magnets["H_{demag}"].field
    H_demag_max = np.max(H_demag, axis=0)
    magnets.add_solution(
        SolutionMat(
            label="H_{demag,max}",
            type_element="triangle",
            field=H_demag_max,
            indice=magnets["H_{demag}"].indice,
            axis_name=["indice"],
            axis_size=[H_demag_max.size],
            unit="A/m",
        )
    )
    scene(magnets.plot_contour(label="H_{demag,max}", title=worst, is_show_fig=False))
    return H_demag, magnets, worst, worst_output


@app.cell
def _(H_demag, T_mag, mo, np, plt, worst, worst_output):
    # Knee field of the magnets of the worst variant at their temperature [A/m]
    material = worst_output.simu.machine.rotor.hole[0].magnet_0.mat_type.mag
    Hk_worst = material.get_Hk(T_op=T_mag)

    # Plot the demagnetizing field over time of the most loaded element, against the knee field
    element = int(np.argmax(np.max(H_demag, axis=0)))
    fig_time, ax_time = plt.subplots(figsize=(8, 4))
    ax_time.plot(H_demag[:, element] / 1e3, "o-", label="most loaded element")
    ax_time.plot(np.mean(H_demag, axis=1) / 1e3, "s-", label="mean of the magnets")
    ax_time.axhline(Hk_worst / 1e3, color="k", linestyle=":", label="knee field")
    ax_time.set_xlabel("Time step (rotor frame, one period)")
    ax_time.set_ylabel("Demagnetizing field [kA/m]")
    ax_time.set_title(worst)
    ax_time.legend()
    mo.vstack([fig_time])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Limits

    - **One pass**: the field is computed with the magnets at their full remanence. A demagnetized region has a lower
      remanence, which changes the field around it (usually towards more demagnetization of its neighbours): the
      indicators are those of the first exposure, not of a converged state.
    - **The curve is a model**: from $B_r$, $H_{cj}$ and the squareness of the grade. A measured curve of the supplier
      at the temperature, when there is one, is better; the minimum values of a grade are conservative.
    - **Mesh**: the indicators come from the elements of the magnets, few with the default mesh of FEMM (a few tens on
      1/8 of the Prius). The demagnetization starts at the corners of the magnets, where the field is the largest:
      refine the mesh of the magnets to locate it (`MagFEMM.Kmesh_fineness`).
    - **Uniform temperature**, the one of `T_mag`; 2D (the end effects of the magnets ignored); the time steps of the
      simulation only (the worst point between two steps is missed: refine the time steps until the
      indicators stop changing).
    """)
    return


@app.cell
def test_demagnetization(use_case):
    # Run the use case at the fidelity "fast": at the maximum defluxing, N42SH is demagnetized, not N42UH
    result_fast = use_case(fidelity="fast")
    area = {
        label: result_fast.get_output(label).mag.demag_area_ratio
        for label in result_fast.variants
    }
    sh_deflux = next(v for k, v in area.items() if "N42SH" in k and "defluxing" in k)
    uh_deflux = next(v for k, v in area.items() if "N42UH" in k and "defluxing" in k)
    assert 0 < sh_deflux < 0.2
    assert uh_deflux == 0


if __name__ == "__main__":
    app.run()
