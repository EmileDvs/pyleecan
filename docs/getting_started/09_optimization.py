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
    # Optimize a machine

    A constrained global optimization of the **Toyota Prius**: maximize the mean torque and minimize the first
    harmonic of the torque, by changing the opening of the stator slots and the external radius of the rotor, with a
    constraint on the torque ripple. The optimization is a multi-simulation (`VarOpti`): each individual is a copy of
    the simulation with its design variables set, run, and evaluated by the objectives and constraints. In a use case,
    it is the multi-simulation of the study.

    Run it from the terminal with `uv run --group notebook marimo edit docs/getting_started/09_optimization.py`.
    """)
    return


@app.cell
def _():
    import matplotlib.pyplot as plt

    from pyleecan.magnetics import MagFEMM
    from pyleecan.optimization import (
        OptiConstraint,
        OptiDesignVarInterval,
        OptiDesignVarSet,
        OptiGenAlgNsga2Deap,
        OptiObjective,
    )
    from pyleecan.simulation import InputCurrent, OPdq, VarOpti
    from pyleecan.use_case import UseCaseSimu

    return (
        InputCurrent,
        MagFEMM,
        OPdq,
        OptiConstraint,
        OptiDesignVarInterval,
        OptiDesignVarSet,
        OptiGenAlgNsga2Deap,
        OptiObjective,
        UseCaseSimu,
        VarOpti,
        plt,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The problem

    **Objectives** (`OptiObjective`, minimized): the opposite of the mean torque, and the first harmonic of the torque.
    An objective reads the output of a simulation, as a data keeper: a function, or its source as a string (a string is
    saved with the object, a function is not).

    **Design variables**: `OptiDesignVarInterval` for a continuous one (the slot opening, between 0 and the slot width),
    `OptiDesignVarSet` for a discrete one (the rotor radius, one of four values). Each one has a setter (where the
    value goes in the simulation, starting with `simu`) and a `get_value` drawing the values of the first generation.

    **Constraints** (`OptiConstraint`): a value read in the output compared with a limit (`"<="`, `"=="`...): here the
    peak-to-peak torque ripple below 700 N.m.
    """)
    return


@app.cell
def _(OptiConstraint, OptiDesignVarInterval, OptiDesignVarSet, OptiObjective):
    from pyleecan import load_machine

    # Machine and the values of its design variables
    machine = load_machine("Toyota_Prius")
    W2 = machine.stator.slot.W2  # Slot width [m]
    Rext = machine.rotor.Rext  # Rotor external radius [m]

    # Objectives: maximize the mean torque, minimize the first harmonic of the torque
    objectives = [
        OptiObjective(
            name="Maximization of the average torque",
            symbol="Tem_av",
            unit="N.m",
            keeper="lambda output: -abs(output.mag.Tem_av)",
        ),
        OptiObjective(
            name="Minimization of the first torque harmonic",
            symbol="Tem_h1",
            unit="N.m",
            keeper="lambda output: output.mag.Tem.get_magnitude_along('freqs')['T_{em}'][1]",
        ),
    ]

    # Design variables: the slot opening (continuous), the rotor radius (one of four values)
    design_variables = [
        OptiDesignVarInterval(
            name="Stator slot opening",
            symbol="SW0",
            unit="m",
            space=[0, W2],
            get_value="lambda space: random.uniform(*space)",
            setter="simu.machine.stator.slot.W0",
        ),
        OptiDesignVarSet(
            name="Rotor ext radius",
            symbol="Rext",
            unit="m",
            space=[0.998 * Rext, 0.999 * Rext, Rext, 1.001 * Rext],
            get_value="lambda space: random.choice(space)",
            setter="simu.machine.rotor.Rext",
        ),
    ]

    # Constraint: the peak-to-peak torque ripple below 700 N.m
    constraints = [
        OptiConstraint(
            name="Torque ripple",
            type_const="<=",
            value=700,
            keeper="lambda output: abs(output.mag.Tem_rip_pp)",
        )
    ]
    return constraints, design_variables, machine, objectives


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The solver and the use case

    The solver is separate from the problem: `OptiGenAlgNsga2Deap` solves it with the genetic algorithm NSGA-II (K. Deb
    et al., IEEE Trans. Evol. Comput. 6(2), 2002), from a population (`size_pop`) over generations (`nb_gen`), with the
    probabilities of crossover (`p_cross`) and mutation (`p_mutate`); `OptiBayesAlgSmoot` with a Bayesian optimization
    (see the use case of the optimization of an SCIM). The simulation of an individual: the Prius at -100 + 200j Arms
    and 2000 rpm, a coarse mesh.
    """)
    return


@app.cell
def _(
    InputCurrent,
    MagFEMM,
    OPdq,
    OptiGenAlgNsga2Deap,
    UseCaseSimu,
    VarOpti,
    constraints,
    design_variables,
    machine,
    objectives,
):
    use_case = UseCaseSimu(
        name="Prius_optimization",
        machines=[machine],
        input=InputCurrent(
            OP=OPdq(N0=2000, Id_ref=-100, Iq_ref=200), Nt_tot=16, Na_tot=1024
        ),
        # FEMM on a coarse mesh (its quality traded for the number of individuals)
        mag=MagFEMM(
            is_periodicity_a=True,
            is_periodicity_t=True,
            Kmesh_fineness=0.2,
            Kgeo_fineness=0.2,
        ),
        var_simu=VarOpti(
            paramexplorer_list=design_variables,
            objective_list=objectives,
            constraint_list=constraints,
            solver=OptiGenAlgNsga2Deap(size_pop=16, nb_gen=8, p_mutate=0.5),
        ),
        # Two generations of four individuals at the fidelity "fast"
        fast={
            "var_simu": {"solver": {"size_pop": 4, "nb_gen": 2}},
            "input": {"Nt_tot": 4},
        },
    )
    return (use_case,)


@app.cell
def _(mo):
    # Choice of the fidelity and button running the optimization
    fidelity = mo.ui.dropdown(options=["fast", "full"], value="fast", label="Fidelity")
    run_button = mo.ui.run_button(label="Run the optimization")
    mo.hstack([fidelity, run_button], justify="start")
    return fidelity, run_button


@app.cell
def _(fidelity, mo, run_button, use_case):
    # Wait for the button, then run the generations (each individual a FEMM simulation)
    mo.stop(
        not run_button.value,
        mo.md("Choose the fidelity and press **Run the optimization**."),
    )
    xoutput = use_case(fidelity=fidelity.value).output
    return (xoutput,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Results

    The output (`XOutput`) keeps the design variables, objectives and constraints of every individual, with its
    generation (`ngen`). `plot_generation` plots the individuals, `plot_pareto` the Pareto front, in the space of the
    objectives or of the design variables (the symbols of either).
    """)
    return


@app.cell
def _(plt, xoutput):
    # Plot the individuals and the Pareto front, in the space of the objectives and of the design variables
    fig_opti, axs = plt.subplots(2, 2, figsize=(9, 8))
    xoutput.plot_generation(x_symbol="Tem_av", y_symbol="Tem_h1", ax=axs[0, 0])
    xoutput.plot_generation(x_symbol="SW0", y_symbol="Rext", ax=axs[0, 1])
    # The Pareto front is computed by the solver (of the simulation of the output)
    solver = xoutput.simu.var_simu.solver
    xoutput.plot_pareto(
        x_symbol="Tem_av", y_symbol="Tem_h1", ax=axs[1, 0], solver=solver
    )
    xoutput.plot_pareto(x_symbol="SW0", y_symbol="Rext", ax=axs[1, 1], solver=solver)
    fig_opti.tight_layout()
    fig_opti
    return


@app.cell
def test_optimization(use_case):
    # Run two generations of four individuals: every individual evaluated, the constraint kept by the Pareto front
    xoutput_fast = use_case(fidelity="fast").output
    generations = xoutput_fast["ngen"].result
    assert sorted(set(generations)) == [0, 1]
    assert (
        len(generations)
        == len(xoutput_fast["Tem_av"].result)
        == len(xoutput_fast["Tem_h1"].result)
    )
    return


if __name__ == "__main__":
    app.run()
