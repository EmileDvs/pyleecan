"""Vendored smoot: Bayesian multi-objective optimization on smt."""

import numpy as np
import pytest

pytest.importorskip("smt")

from pyleecan._vendor.smoot.smoot import MOO


def two_objectives(x):
    """Two parabolas of minima 0 and 1."""
    return np.array([x[:, 0] ** 2, (x[:, 0] - 1) ** 2]).T


def start_points(random_state):
    """Points of the initial design of experiments (LHS of smt) of a short optimization."""
    moo = MOO(
        n_iter=1,
        n_start=5,
        xlimits=np.array([[-1.0, 2.0]]),
        random_state=random_state,
        n_gen=5,
        pop_size=10,
    )
    moo.optimize(two_objectives)
    return moo.modeles[0].training_points[None][0][0][:5].ravel()


def test_random_state():
    """The seed is given to the sampling of smt (named seed since smt 2.15: the option was refused)."""
    assert np.array_equal(start_points(0), start_points(0))
    assert not np.array_equal(start_points(0), start_points(1))
