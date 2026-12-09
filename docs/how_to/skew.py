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
    # Skew a lamination

    A skew (`Skew`) turns a lamination along its axis: continuously (`is_step=False`) or in steps (`Nstep`), along a
    line (`"linear"`), a V (`"vshape"`), a zig-zag, a function or angles given (`"user-defined"`). Its angle is given by
    a rate in slot pitches (`rate`) or overall (`angle_overall`). The magnetic models compute a skewed machine slice by
    slice; the effect of the skew on the torque: [skew and cogging torque](../explanation/skew_cogging.py).

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/skew.py`.
    """)
    return


@app.cell
def _():
    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.machine import Skew

    return Skew, load_machine, np, plt


@app.cell
def _(Skew, load_machine, plt):
    # Skew the rotor of an induction machine continuously, along a line (rate: 36/28 slot pitch)
    scim = load_machine("Railway_Traction")
    scim.rotor.skew = Skew(type_skew="linear", rate=36 / 28, is_step=False)

    # Plot the angle of the rotor along its axis
    fig_scim, ax_scim = plt.subplots()
    scim.rotor.skew.plot(fig=fig_scim, ax=ax_scim, lam=scim.rotor, machine=scim)
    fig_scim
    return


@app.cell
def _(Skew, load_machine, plt):
    # Skew the rotor of the Toyota Prius in a V of 5 steps (rate: 2 stator slot pitches)
    prius = load_machine("Toyota_Prius")
    prius.rotor.skew = Skew(type_skew="vshape", rate=2, is_step=True, Nstep=5)

    # Plot the angle of each step along the axis
    fig_prius, ax_prius = plt.subplots()
    prius.rotor.skew.plot(fig=fig_prius, ax=ax_prius, lam=prius.rotor, machine=prius)
    fig_prius
    return (prius,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    `comp_angle` gives the angle of each step and the positions along the axis (the boundaries of the steps), and sets
    the overall angle: the rate times the slot pitch (of the stator for a machine with magnets, of the rotor otherwise).
    """)
    return


@app.cell
def _(mo, np, prius):
    # Compute the angles of the steps and the overall angle of the skew
    angles, z_positions = prius.rotor.skew.comp_angle(lam=prius.rotor, machine=prius)
    mo.md(f"""
    Angles of the steps: {", ".join(f"{np.degrees(angle):.1f}" for angle in angles)} deg; positions of their boundaries:
    {", ".join(f"{1e3 * z:.1f}" for z in z_positions)} mm; overall angle
    {np.degrees(prius.rotor.skew.angle_overall):.1f} deg.
    """)
    return


@app.cell
def test_skew_angles(Skew, load_machine, np):
    # The V of 5 steps of the Prius: overall angle of 2 stator slot pitches, steps symmetric about the middle
    machine = load_machine("Toyota_Prius")
    machine.rotor.skew = Skew(type_skew="vshape", rate=2, is_step=True, Nstep=5)
    step_angles, _z = machine.rotor.skew.comp_angle(lam=machine.rotor, machine=machine)
    assert np.isclose(
        machine.rotor.skew.angle_overall, 2 * 2 * np.pi / machine.stator.get_Zs()
    )
    assert np.allclose(step_angles, step_angles[::-1])
    assert np.isclose(
        max(step_angles) - min(step_angles), machine.rotor.skew.angle_overall
    )
    return


if __name__ == "__main__":
    app.run()
