"""Efficiency of a motor or a generator from its electrical and mechanical powers."""

from __future__ import annotations

import numpy as np


def comp_efficiency(P_in: np.ndarray | float, P_out: np.ndarray | float) -> np.ndarray:
    """Efficiency from the electrical and mechanical powers in the motor convention.

    Positive for a motor, negative for a generator: P_out / P_in for a motor, P_in / P_out for a generator (the
    electrical power given over the mechanical one taken), 0 otherwise (the losses not covered); NaN where a power is
    NaN.

    Parameters
    ----------
    P_in : ndarray or float
        Electrical power taken by the machine (negative: given) [W]
    P_out : ndarray or float
        Mechanical power given by the machine (negative: taken) [W]

    Returns
    -------
    efficiency : ndarray
        Efficiency, between 0 and 1
    """
    P_in, P_out = np.broadcast_arrays(np.asarray(P_in, float), np.asarray(P_out, float))
    with np.errstate(divide="ignore", invalid="ignore"):
        # Motor: both powers positive
        efficiency = np.where((P_in > 0) & (P_out > 0), P_out / P_in, 0.0)

        # Generator: both powers negative
        efficiency = np.where((P_in < 0) & (P_out < 0), P_in / P_out, efficiency)

    # Unknown powers
    efficiency[np.isnan(P_in) | np.isnan(P_out)] = np.nan
    return efficiency
