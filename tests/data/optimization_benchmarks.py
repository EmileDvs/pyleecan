"""Multi-objective benchmark problems for the optimizers, with their analytical Pareto fronts.

The objectives are computed from the design variables by the evaluation function of the problem: the simulation runs
no physical model (a machine and an input hold the design variables).

- Binh and Korn: T. Binh and U. Korn, "MOBES: A multiobjective evolution strategy for constrained optimization
  problems", Mendel 97, pp. 176-182, 1997; 2 variables, 2 constraints.
- ZDT3: E. Zitzler, K. Deb and L. Thiele, "Comparison of multiobjective evolutionary algorithms: empirical results",
  Evolutionary Computation 8(2), 2000; 30 variables, disconnected front.
"""

import random

import numpy as np

from pyleecan import load_machine
from pyleecan.import_data.import_matrix_val import ImportMatrixVal
from pyleecan.optimization.opti_constraint import OptiConstraint
from pyleecan.optimization.opti_design_var_interval import OptiDesignVarInterval
from pyleecan.optimization.opti_objective import OptiObjective
from pyleecan.optimization.opti_problem import OptiProblem
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_slip import OPslip
from pyleecan.simulation.simu1 import Simu1

OBJECTIVES = [
    OptiObjective(
        name="First objective", symbol="obj1", keeper="lambda output: output.mag.Tem_av"
    ),
    OptiObjective(
        name="Second objective",
        symbol="obj2",
        keeper="lambda output: output.mag.Tem_rip_norm",
    ),
]
"""Objectives to minimize, stored by the evaluation function in the magnetic output"""


def seed(value=0):
    """Fix the random generators of the optimizers (random: genetic algorithm, numpy: design variables, smoot)."""
    random.seed(value)
    np.random.seed(value)


def simulation(name, n_rotor_currents=30):
    """Simulation without physical model holding the design variables (slot heights, rotor currents)."""
    simu = Simu1(name=name, machine=load_machine("Railway_Traction"))
    simu.input = InputCurrent(
        OP=OPslip(N0=3000, I0_ref=0, IPhi0_ref=0, slip_ref=0),
        Ir=ImportMatrixVal(value=np.zeros(n_rotor_currents)),
        Nt_tot=2,
        Na_tot=64,
    )
    simu.mag = None
    simu.mech = None
    return simu


def binh_korn_evaluate(output):
    """Objectives of Binh and Korn: f1 = 4 x^2 + 4 y^2, f2 = (x - 5)^2 + (y - 5)^2."""
    x = output.simu.machine.rotor.slot.H0
    y = output.simu.machine.stator.slot.H0
    output.mag.Tem_av = 4 * x**2 + 4 * y**2
    output.mag.Tem_rip_norm = (x - 5) ** 2 + (y - 5) ** 2


def binh_korn_problem():
    """Problem of Binh and Korn: x in [0, 5] (rotor slot height), y in [0, 3] (stator slot height), 2 constraints."""
    design_var = [
        OptiDesignVarInterval(
            name="x",
            symbol="x",
            space=[0, 5],
            get_value="lambda space: random.uniform(*space)",
            setter="simu.machine.rotor.slot.H0",
        ),
        OptiDesignVarInterval(
            name="y",
            symbol="y",
            space=[0, 3],
            get_value="lambda space: random.uniform(*space)",
            setter="simu.machine.stator.slot.H0",
        ),
    ]
    constraints = [
        OptiConstraint(
            name="first",
            keeper="lambda output: (output.simu.machine.rotor.slot.H0 - 5) ** 2 + output.simu.machine.stator.slot.H0 ** 2",
            type_const="<=",
            value=25,
        ),
        OptiConstraint(
            name="second",
            keeper="lambda output: (output.simu.machine.rotor.slot.H0 - 8) ** 2 + (output.simu.machine.stator.slot.H0 + 3) ** 2",
            type_const=">=",
            value=7.7,
        ),
    ]
    return OptiProblem(
        simu=simulation("Binh_and_Korn"),
        design_var=design_var,
        obj_func=[objective.model_copy(deep=True) for objective in OBJECTIVES],
        constraint=constraints,
        eval_func=binh_korn_evaluate,
    )


def binh_korn_front(n=3001):
    """Analytical Pareto front of Binh and Korn: x = y in [0, 3], then y = 3 and x in [3, 5] (f1, f2 in columns)."""
    t = np.linspace(0, 3, n)
    x = np.linspace(3, 5, n)
    return np.vstack(
        [
            np.column_stack([8 * t**2, 2 * (t - 5) ** 2]),
            np.column_stack([4 * x**2 + 36, (x - 5) ** 2 + 4]),
        ]
    )


def zdt3_evaluate(output):
    """Objectives of ZDT3: f1 = x0, f2 = g (1 - sqrt(f1 / g) - f1 / g sin(10 pi f1)), g = 1 + 9 / 29 sum(x1..x29)."""
    x = output.simu.input.Ir.value
    g = 1 + (9 / 29) * np.sum(x[1:])
    f1 = x[0]
    output.mag.Tem_av = f1
    output.mag.Tem_rip_norm = g * (
        1 - np.sqrt(f1 / g) - (f1 / g) * np.sin(10 * np.pi * f1)
    )


def zdt3_problem():
    """Problem ZDT3: 30 variables in [0, 1] (the rotor currents of the input)."""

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
    return OptiProblem(
        simu=simulation("ZDT3"),
        design_var=design_var,
        obj_func=[objective.model_copy(deep=True) for objective in OBJECTIVES],
        eval_func=zdt3_evaluate,
    )


def zdt3_front(n=20001):
    """Analytical Pareto front of ZDT3 (g = 1): the non-dominated points of f2 = 1 - sqrt(f1) - f1 sin(10 pi f1)."""
    f1 = np.linspace(0, 1, n)
    f2 = 1 - np.sqrt(f1) - f1 * np.sin(10 * np.pi * f1)
    keep = [i for i in range(n) if not np.any((f1 <= f1[i]) & (f2 < f2[i]))]
    return np.column_stack([f1[keep], f2[keep]])


def front_distance(xoutput, front):
    """Distance of each Pareto point of an optimization to the analytical front, in units of the ranges of the front."""
    index = xoutput.get_pareto_index()
    points = np.column_stack(
        [
            np.array(xoutput[symbol].result, dtype=float)[index]
            for symbol in ("obj1", "obj2")
        ]
    )
    scale = np.ptp(front, axis=0)
    return np.min(
        np.linalg.norm((points[:, None, :] - front[None]) / scale, axis=-1), axis=1
    )
