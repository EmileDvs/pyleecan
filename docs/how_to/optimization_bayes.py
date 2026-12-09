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
    # Optimize with a Bayesian algorithm and an evaluation of your own

    The Bayesian optimization (`OptiBayesAlgSmoot`, the smoot library) replaces the objectives by surrogate models
    (Gaussian processes) fitted on the points evaluated, and searches their optimum with NSGA-II: far fewer evaluations
    than a genetic algorithm on the objectives themselves (how it works: `../explanation/bayesian_optimization.py`).

    The problem (`OptiProblem`) is the one of `../getting_started/09_optimization.py`, with an evaluation function of
    your own (`eval_func`) in place of the run of the simulation: here the test function ZDT3 (E. Zitzler, K. Deb and L.
    Thiele, Evolutionary Computation 8(2), 2000) of 30 variables, stored in the input of a simulation (its rotor
    currents) and its objectives in the output. The solver is given the problem, which keeps it usable for another
    solver.

    Run it from the terminal with `uv run --group notebook marimo edit docs/how_to/optimization_bayes.py`.
    """)
    return


@app.cell
def _():
    import matplotlib.pyplot as plt
    import numpy as np

    from pyleecan import load_machine
    from pyleecan.import_data import ImportMatrixVal
    from pyleecan.optimization import (
        OptiBayesAlgSmoot,
        OptiDesignVarInterval,
        OptiObjective,
        OptiProblem,
    )
    from pyleecan.simulation import InputCurrent, OPslip, Simu1

    return (
        ImportMatrixVal,
        InputCurrent,
        OPslip,
        OptiBayesAlgSmoot,
        OptiDesignVarInterval,
        OptiObjective,
        OptiProblem,
        Simu1,
        load_machine,
        np,
        plt,
    )


@app.cell
def _(
    ImportMatrixVal,
    InputCurrent,
    OPslip,
    OptiDesignVarInterval,
    OptiObjective,
    OptiProblem,
    Simu1,
    load_machine,
    np,
):
    def zdt3_problem():
        """Problem ZDT3: 30 variables in [0, 1] (the rotor currents of an input), its own evaluation function."""
        # Simulation holding the variables: no model is run
        simu = Simu1(name="ZDT3", machine=load_machine("Railway_Traction"))
        simu.input = InputCurrent(
            OP=OPslip(N0=3000, I0_ref=0, IPhi0_ref=0, slip_ref=0),
            Ir=ImportMatrixVal(value=np.zeros(30)),
            Nt_tot=2,
            Na_tot=64,
        )
        simu.mag = None
        simu.mech = None

        # Evaluation of ZDT3: f1 = x0, f2 = g (1 - sqrt(f1 / g) - f1 / g sin(10 pi f1)), g = 1 + 9 / 29 sum(x1..x29)
        def evaluate(output):
            x = output.simu.input.Ir.value
            g = 1 + (9 / 29) * np.sum(x[1:])
            f1 = x[0]
            output.mag.Tem_av = f1
            output.mag.Tem_rip_norm = g * (
                1 - np.sqrt(f1 / g) - (f1 / g) * np.sin(10 * np.pi * f1)
            )

        # Design variables: each rotor current between 0 and 1, set by a function
        def setter(i):
            def set_current(simu, value):
                simu.input.Ir.value[i] = value

            return set_current

        design_var = [
            OptiDesignVarInterval(
                name=f"x{i}",
                symbol=f"x{i}",
                space=[0, 1],
                get_value=lambda space: np.random.uniform(*space),
                setter=setter(i),
            )
            for i in range(30)
        ]

        # Objectives: the two values of the evaluation, kept in the output
        objectives = [
            OptiObjective(
                symbol="obj1",
                name="Objective 1",
                keeper="lambda output: output.mag.Tem_av",
            ),
            OptiObjective(
                symbol="obj2",
                name="Objective 2",
                keeper="lambda output: output.mag.Tem_rip_norm",
            ),
        ]
        return OptiProblem(
            simu=simu, design_var=design_var, obj_func=objectives, eval_func=evaluate
        )

    def zdt3_front(n=20001):
        """Analytical Pareto front of ZDT3 (g = 1): the non-dominated points of f2 = 1 - sqrt(f1) - f1 sin(10 pi f1)."""
        f1 = np.linspace(0, 1, n)
        f2 = 1 - np.sqrt(f1) - f1 * np.sin(10 * np.pi * f1)
        keep = [i for i in range(n) if not np.any((f1 <= f1[i]) & (f2 < f2[i]))]
        return np.column_stack([f1[keep], f2[keep]])

    return zdt3_front, zdt3_problem


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The solver

    | Parameter | Description | Default |
    |---|---|---|
    | `problem` | Problem to solve | |
    | `nb_start` | Number of points evaluated to start the Gaussian processes | 30 |
    | `nb_iter` | Number of iterations (surrogates fitted, optimized, new points evaluated) | 5 |
    | `nb_gen`, `size_pop` | Generations and population of NSGA-II on the surrogates | 100, 40 |
    | `random_state` | Seed of the random draws (`None`: different at each run) | None |
    """)
    return


@app.cell
def _(mo):
    # Choice of the size of the run and button running it
    size = mo.ui.dropdown(options=["small", "full"], value="small", label="Run")
    run_button = mo.ui.run_button(label="Run the optimization")
    mo.hstack([size, run_button], justify="start")
    return run_button, size


@app.cell
def _(OptiBayesAlgSmoot, mo, np, run_button, size, zdt3_problem):
    # Wait for the button, then solve ZDT3 (small: a few points to check the workflow)
    mo.stop(
        not run_button.value,
        mo.md("Choose the size and press **Run the optimization**."),
    )
    settings = (
        {"nb_start": 300, "nb_iter": 10, "nb_gen": 100, "size_pop": 40}
        if size.value == "full"
        else {"nb_start": 30, "nb_iter": 2, "nb_gen": 20, "size_pop": 20}
    )
    np.random.seed(0)  # The first points of the design variables (get_value)
    xoutput = OptiBayesAlgSmoot(
        problem=zdt3_problem(), random_state=0, **settings
    ).solve()
    return (xoutput,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Results

    The output (`XOutput`) keeps the points evaluated, their objectives and generation; `plot_pareto` plots the Pareto
    front of the solver, here against the analytical front of ZDT3.
    """)
    return


@app.cell
def _(plt, xoutput, zdt3_front):
    # Plot the Pareto front found against the analytical one
    front = zdt3_front()
    fig_pareto, ax_pareto = plt.subplots()
    ax_pareto.plot(
        front[:, 0], front[:, 1], ".", ms=1, color="grey", label="Analytical front"
    )
    xoutput.plot_pareto(
        x_symbol="obj1",
        y_symbol="obj2",
        ax=ax_pareto,
        solver=xoutput.simu.var_simu.solver,
    )
    ax_pareto.legend()
    fig_pareto
    return


@app.cell
def test_bayes_zdt3(OptiBayesAlgSmoot, np, zdt3_problem):
    # A small run: every point evaluated, the Pareto front found within the domain of ZDT3 (f1 in [0, 1])
    np.random.seed(0)
    result = OptiBayesAlgSmoot(
        problem=zdt3_problem(),
        nb_start=10,
        nb_iter=1,
        nb_gen=5,
        size_pop=8,
        random_state=0,
    ).solve()
    f1 = np.array(result["obj1"].result)
    assert len(f1) == len(result["obj2"].result) > 0
    pareto = result.get_pareto_index()
    assert len(pareto) > 0 and np.all((f1[pareto] >= 0) & (f1[pareto] <= 1))
    return


if __name__ == "__main__":
    app.run()
