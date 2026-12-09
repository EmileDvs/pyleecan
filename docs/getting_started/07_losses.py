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
    # Compute the losses

    Each physical model computes its losses with the loss models it holds (`loss_dict`): the electrical model the
    Joule losses of the windings, the magnetic model the losses of the cores, of the magnets and of the proximity effect
    from its mesh solution. Their sum is the overall loss of the output (`output.loss`).

    The **SPMSM of the FEMM wiki** (D. Meeker, "Rotating Losses in a Surface Mount Permanent Magnet Motor",
    https://www.femm.info/wiki/SPMLoss: 60 W, 18 slots, 8 pole pairs), its losses compared with the ones of the wiki,
    then the **Toyota Prius** with loss models chosen by hand. Run it from the terminal with
    `uv run --group notebook marimo edit docs/getting_started/07_losses.py`.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The loss models

    **Cores** (`LossModelSteinmetz`, `LossModelBertotti`): the loss density of each element of the mesh, from the
    harmonics $\nu$ of its flux density (the formula holds for a sinusoidal flux density: the loss is the sum over the
    harmonics),

    $$P = \sum_\nu k_{hy} f_\nu^{\alpha_f} B_\nu^{\alpha_B} + k_{ed} f_\nu^2 B_\nu^2 \quad \text{(Steinmetz)}, \qquad
    P = \sum_\nu k_{hy} f_\nu B_\nu^{\alpha_B} + k_{ed} f_\nu^2 B_\nu^2 + k_{ex} f_\nu^{1.5} B_\nu^{1.5} \quad
    \text{(Bertotti)}$$

    the coefficients fitted on the loss data of the material, or given; divided by the stacking factor of the sheets.

    **Magnets** (`LossModelMagnet`, D. Ishak, Z. Q. Zhu and D. Howe, IEEE Trans. Magn. 41(9), 2005): the current
    density of the magnets from the vector potential, $J_m = -j \sigma_m \omega (A_z - \bar{A_z})$ for each harmonic (the
    mean of $A_z$ on the magnet: no net current), and the loss density $P = k_{seg} J_m^2 / (2 \sigma_m)$, with the
    segmentation of the magnets in $N_{seg}$ blocks of length $L_{mag}$ and width $W_{mag}$:
    $k_{seg} = ((L_{mag} + W_{mag}) / (L_{mag} N_{seg} + W_{mag}))^2$.

    **Joule** (`LossModelJoule`): $R I^2$ of the windings at their temperature, with the skin effect (J. Pyrhonen, T.
    Jokinen and V. Hrabovcova, *Design of Rotating Electrical Machines*, Wiley, 2013) or without (`type_skin_effect=0`).

    **Proximity** (`LossModelProximity`): the eddy currents in the wires from the flux density of the slots (the slot
    is one uniform source of current in the model), $P = k_p f^2 B^2$ with $k_p = k_{fill} \pi^2 \sigma_w d_w^2 / 8$.
    """)
    return


@app.cell
def _():
    from multiprocessing import cpu_count

    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import USER_DIR, load_machine
    from pyleecan.electrical import Electrical
    from pyleecan.loss import (
        LossModelJoule,
        LossModelMagnet,
        LossModelProximity,
        LossModelSteinmetz,
    )
    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import InputCurrent, OPdq
    from pyleecan.use_case import Reference, UseCaseSimu

    def figure(plot, *args, **kwargs):
        """Figure of a plot method (drawn, not shown in a window)."""
        plot(*args, is_show_fig=False, **kwargs)
        return plt.gcf()

    return (
        Electrical,
        InputCurrent,
        LossModelJoule,
        LossModelMagnet,
        LossModelProximity,
        LossModelSteinmetz,
        MagFEMM,
        OPdq,
        Reference,
        USER_DIR,
        UseCaseSimu,
        cpu_count,
        figure,
        load_machine,
        np,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The SPMSM of the FEMM wiki

    4000 rpm, 1.41 Arms on the q axis; the coefficients of the wiki for the cores (Steinmetz with $\alpha_f = 1$,
    $\alpha_B = 2$) and the proximity effect, the windings at 120 degC without skin effect, the mesh of the airgap of
    the wiki. The values asked of the output are the losses by name, their sum and the electromagnetic power; the
    references are the ones of the wiki (within 10 %; the rotor core loss, 0.06 W of 9.3 W, within 0.02 W).
    """)
    return


@app.cell
def _(
    Electrical,
    InputCurrent,
    LossModelJoule,
    LossModelMagnet,
    LossModelProximity,
    LossModelSteinmetz,
    MagFEMM,
    OPdq,
    Reference,
    UseCaseSimu,
    cpu_count,
    load_machine,
    np,
):
    # Core loss coefficients of the wiki [W/(m3*T2*Hz), W/(m3*T2*Hz2)], proximity coefficient (sigma_w * Hwire * Wwire)
    core = {
        "k_hy": 143 / 7700,
        "k_ed": 0.530 / 7700,
        "alpha_f": 1,
        "alpha_B": 2,
        "is_stacking_factor": True,
    }
    k_p = 4.1018

    # Losses, power and overall loss of the wiki [W]
    overall = (
        "stator joule + stator core + stator proximity + rotor core + rotor magnets"
    )
    wiki = {
        "total_power": 62.30,
        "stator core": 3.41,
        "stator proximity": 0.06,
        "stator joule": 4.37,
        "rotor magnets": 1.38,
        overall: 9.27,
    }
    loss_names = [
        "stator core",
        "stator joule",
        "stator proximity",
        "rotor core",
        "rotor magnets",
    ]

    # Values asked: the losses by name, their sum, the electromagnetic power
    results = {name: f"loss.loss_dict.{name}.scalar_value" for name in loss_names}
    results |= {overall: "loss.overall.scalar_value", "total_power": "mag.Pem_av"}
    references = [
        Reference(name=name, value=value, rtol=0.1, source="femm.info/wiki/SPMLoss")
        for name, value in wiki.items()
    ]
    references.append(
        Reference(
            name="rotor core",
            value=0.057,
            rtol=0,
            atol=0.02,
            source="femm.info/wiki/SPMLoss",
        )
    )

    use_case_wiki = UseCaseSimu(
        name="SPMSM_losses_FEMM_wiki",
        machines=[load_machine("SPMSM_18s16p_loss")],
        input=InputCurrent(
            Nt_tot=16 * 10 * 2,
            Na_tot=1000 * 2,
            OP=OPdq(N0=4000, Id_ref=0, Iq_ref=np.sqrt(2)),
            is_periodicity_t=True,
            is_periodicity_a=True,
        ),
        # Joule losses in the electrical model (120 degC, no skin effect)
        elec=Electrical(
            Tsta=120,
            type_skin_effect=0,
            loss_dict={
                "stator joule": LossModelJoule(
                    group="stator winding", type_skin_effect=0
                )
            },
        ),
        # The other losses in the magnetic model, from its mesh solution
        mag=MagFEMM(
            is_periodicity_a=True,
            is_periodicity_t=True,
            is_get_meshsolution=True,
            FEMM_dict_enforced={
                "mesh": {
                    "meshsize_airgap": 0.00014,
                    "elementsize_airgap": 0.00014,
                    "smart_mesh": 0,
                }
            },
            loss_dict={
                "stator core": LossModelSteinmetz(group="stator core", **core),
                "stator proximity": LossModelProximity(group="stator winding", k_p=k_p),
                "rotor core": LossModelSteinmetz(group="rotor core", **core),
                "rotor magnets": LossModelMagnet(group="rotor magnets"),
            },
        ),
        nb_worker=cpu_count(),
        results=results,
        references=references,
        fast={
            "input": {"Nt_tot": 16 * 4 * 2}
        },  # The magnet losses need the harmonics of 1/8 of a period
    )
    return overall, use_case_wiki


@app.cell
def _(mo):
    # Choice of the fidelity and button running the SPMSM
    fidelity_wiki = mo.ui.dropdown(
        options=["fast", "full"], value="fast", label="Fidelity"
    )
    run_wiki = mo.ui.run_button(label="Run the SPMSM")
    mo.hstack([fidelity_wiki, run_wiki], justify="start")
    return fidelity_wiki, run_wiki


@app.cell
def _(fidelity_wiki, mo, run_wiki, use_case_wiki):
    # Wait for the button, then run FEMM and the loss models
    mo.stop(
        not run_wiki.value, mo.md("Choose the fidelity and press **Run the SPMSM**.")
    )
    result_wiki = use_case_wiki(fidelity=fidelity_wiki.value)
    out_wiki = result_wiki.get_output()

    # Show the losses by name, their sum and the power, against the wiki
    wiki_values = {ref.name: ref.value for ref in result_wiki.references if ref.rtol}
    mo.ui.table(
        [
            {
                "value": name,
                "pyleecan [W]": round(value, 2),
                "FEMM wiki [W]": wiki_values.get(name),
            }
            for name, value in result_wiki.values.items()
        ],
        selection=None,
    )
    return (out_wiki,)


@app.cell
def test_losses_of_the_wiki(use_case_wiki):
    # Run the SPMSM at the fidelity "fast" and compare its losses with the wiki
    use_case_wiki(fidelity="fast").check()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The loss models keep their coefficients by frequency: the losses at another speed are computed without another
    simulation (the flux density scaled in time), as in the figure of the wiki:
    """)
    return


@app.cell
def _(figure, np, out_wiki):
    # Plot the losses against the speed, from the coefficients of the loss models
    figure(
        out_wiki.loss.plot_losses, N0_array=np.linspace(10, 8000, 100), output=out_wiki
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The loss density on the mesh: each loss model gives its mesh solution, summed over its frequencies.
    """)
    return


@app.cell
def _(USER_DIR, mo, out_wiki):
    # Plot the loss density of the stator core and of the magnets (images of PyVista)
    images = []
    for name in ("stator core", "rotor magnets"):
        loss_model = out_wiki.loss.loss_dict[name]
        mesh_solution = loss_model.get_mesh_solution(
            out_loss=out_wiki.loss, output=out_wiki
        )
        path_image = (
            f"{USER_DIR}/getting_started/SPMSM_loss_{name.replace(' ', '_')}.png"
        )
        mesh_solution.get_group(loss_model.group).plot_contour(
            "freqs=sum",
            label=f"{name} loss density",
            save_path=path_image,
            is_show_fig=False,
        )
        images.append(mo.image(path_image))
    mo.hstack(images)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The Toyota Prius, loss models chosen by hand

    The loss models of a machine are given by hand, or built by the magnetic model: `get_loss_models` gives the
    models of the cores, the magnets and the proximity effect of the machine, their coefficients fitted on the loss data
    of its materials (here the cores fitted, the others as defined). 1200 rpm, 230 A rms at 140 degrees.
    """)
    return


@app.cell
def _(
    Electrical,
    InputCurrent,
    LossModelJoule,
    MagFEMM,
    OPdq,
    UseCaseSimu,
    cpu_count,
    load_machine,
    np,
):
    # Define the machine and its magnetic model, then its loss models built from the machine
    machine_prius = load_machine("Toyota_Prius")
    magnetic_model = MagFEMM(
        is_periodicity_a=True, is_periodicity_t=True, is_get_meshsolution=True
    )
    magnetic_model.loss_dict = magnetic_model.get_loss_models(machine=machine_prius)

    # Operating point: 230 A rms at 140 degrees, 1200 rpm
    current = 230 * np.exp(1j * 140 * np.pi / 180)
    use_case_prius = UseCaseSimu(
        name="Prius_losses",
        machines=[machine_prius],
        input=InputCurrent(
            Nt_tot=40 * 8,
            Na_tot=200 * 8,
            OP=OPdq(N0=1200, Id_ref=current.real, Iq_ref=current.imag),
            is_periodicity_t=True,
            is_periodicity_a=True,
        ),
        elec=Electrical(
            Tsta=100, loss_dict={"stator joule": LossModelJoule(group="stator winding")}
        ),
        mag=magnetic_model,
        nb_worker=cpu_count(),
        fast={"input": {"Nt_tot": 8 * 8}},
    )
    sorted(magnetic_model.loss_dict)
    return (use_case_prius,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the Prius
    fidelity_prius = mo.ui.dropdown(
        options=["fast", "full"], value="fast", label="Fidelity"
    )
    run_prius = mo.ui.run_button(label="Run the Prius")
    mo.hstack([fidelity_prius, run_prius], justify="start")
    return fidelity_prius, run_prius


@app.cell
def _(fidelity_prius, mo, run_prius, use_case_prius):
    # Wait for the button, then run FEMM and the loss models
    mo.stop(
        not run_prius.value, mo.md("Choose the fidelity and press **Run the Prius**.")
    )
    out_prius = use_case_prius(fidelity=fidelity_prius.value).get_output()
    mo.ui.table(
        [
            {"value": name, "pyleecan [W]": None if value is None else round(value, 1)}
            for name, value in out_prius.loss.get_power_dict(output=out_prius).items()
        ],
        selection=None,
    )
    return (out_prius,)


@app.cell
def _(figure, np, out_prius):
    # Plot the losses of the Prius against the speed
    figure(
        out_prius.loss.plot_losses,
        N0_array=np.linspace(10, 10000, 100),
        output=out_prius,
    )
    return


if __name__ == "__main__":
    app.run()
