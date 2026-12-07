"""get_interpolation_periodic: a field along an axis sampled uniformly on one period, at values anywhere."""

import numpy as np

from pyleecan.scidatatool.utils.interpolations import get_interpolation_periodic

N = 8
"""Samples on the period"""
AXIS = np.linspace(0, 2 * np.pi, N, endpoint=False)
"""Angles of the samples [rad]"""


def test_samples():
    """At the samples (modulo the period): the values taken, no interpolation."""
    values = np.arange(2 * N, dtype=float).reshape(2, N)
    result = get_interpolation_periodic(values, AXIS, AXIS[[3, 0]] + 2 * np.pi, index=1)
    np.testing.assert_array_equal(result, values[:, [3, 0]])
    assert get_interpolation_periodic(values, AXIS, AXIS, index=1) is values


def test_fourier_complex_and_decreasing():
    """A complex field (its negative orders), an axis decreasing: the Fourier series exact."""
    axis = -AXIS
    values = np.exp(2j * axis) + 0.5 * np.exp(-1j * axis)
    new = np.array([0.3, -5.0, 9.0])
    result = get_interpolation_periodic(values, axis, new, index=0, method="fourier")
    np.testing.assert_allclose(
        result, np.exp(2j * new) + 0.5 * np.exp(-1j * new), atol=1e-12
    )


def test_single_sample():
    """One sample: the same value everywhere."""
    result = get_interpolation_periodic(
        np.array([[2.0]]), np.array([0.0]), np.array([1.0, 5.0]), index=1
    )
    np.testing.assert_array_equal(result, [[2.0, 2.0]])
