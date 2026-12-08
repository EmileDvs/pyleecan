"""Efficiency of a motor or a generator from its electrical and mechanical powers."""

import numpy as np

from pyleecan.output.utils.efficiency import comp_efficiency


def test_comp_efficiency():
    """Efficiency of a motor and of a generator.

    Motor: P_out / P_in; generator (negative powers): P_in / P_out; the losses not covered (powers of opposite signs,
    zero): 0; NaN kept.
    """
    P_in = np.array([1000.0, -900.0, 100.0, 0.0, np.nan])
    P_out = np.array([900.0, -1000.0, -50.0, 0.0, 10.0])
    np.testing.assert_allclose(
        comp_efficiency(P_in, P_out), [0.9, 0.9, 0.0, 0.0, np.nan]
    )
    assert comp_efficiency(1000.0, 800.0) == 0.8
