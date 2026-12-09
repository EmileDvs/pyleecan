"""OptiGenAlgNsga2Deap on multi-objective benchmarks: the Pareto front found against the analytical one.

The distance of each Pareto point to the analytical front is in units of the ranges of the objectives on the front
(``tests/data/optimization_benchmarks.py``); the tolerances are the distances measured on 2026-12-09 with a margin.
"""

import numpy as np
import pytest

from pyleecan.optimization.opti_gen_alg_nsga2_deap import OptiGenAlgNsga2Deap
from tests.data.optimization_benchmarks import (
    binh_korn_front,
    binh_korn_problem,
    front_distance,
    seed,
    zdt3_front,
    zdt3_problem,
)


def test_binh_korn():
    """Binh and Korn, 20 individuals, 40 generations: the Pareto points within 2 % of the front (measured: 0.8 %)."""
    seed()
    xoutput = OptiGenAlgNsga2Deap(
        problem=binh_korn_problem(), size_pop=20, nb_gen=40, p_mutate=0.5
    ).solve()
    distance = front_distance(xoutput, binh_korn_front())
    assert distance.size > 20
    assert distance.max() < 0.02


@pytest.mark.slow
@pytest.mark.very_slow
def test_zdt3():
    """ZDT3 (30 variables), 40 individuals, 300 generations: within 10 %, median 3 % (measured: 5.5 % and 1.3 %)."""
    seed()
    xoutput = OptiGenAlgNsga2Deap(
        problem=zdt3_problem(), size_pop=40, nb_gen=300, p_mutate=0.5
    ).solve()
    distance = front_distance(xoutput, zdt3_front())
    assert distance.max() < 0.1
    assert np.median(distance) < 0.03
