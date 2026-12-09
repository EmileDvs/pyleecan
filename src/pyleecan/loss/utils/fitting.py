"""Fitting of the coefficients of the core loss models (Steinmetz, Bertotti) on the loss data of a material.

The fit of the same data with the same fixed coefficients is computed once per process: the simulations of a
multi-simulation each hold a copy of the loss model, without the coefficients fitted by the others.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import TYPE_CHECKING

import numpy as np

from pyleecan._core.errors import FieldMissingError
from pyleecan._core.lazy_modules import scipy_optimize
from pyleecan.import_data.import_matrix import ImportMatrix

if TYPE_CHECKING:
    from pyleecan.material.material import Material

_FIT_CACHE: dict[tuple, tuple[float, ...]] = {}
"""Fitted coefficients by function, fixed coefficients and loss data"""

_FIT_CACHE_SIZE = 64
"""Number of fits kept (the oldest removed first)"""


def get_loss_data(material: Material) -> np.ndarray:
    """Return the loss curves of a material: frequency, flux density and loss density.

    Parameters
    ----------
    material : Material
        Material of a lamination

    Returns
    -------
    loss_data : ndarray
        Matrix of 3 rows: the frequency [Hz], the peak flux density [T] and the loss density [W/kg]

    Raises
    ------
    FieldMissingError
        The material has no loss curves (``mag.LossData`` empty)
    """
    loss_data = material.mag.LossData if material.mag is not None else None
    if (
        loss_data is None or type(loss_data) is ImportMatrix
    ):  # The base class holds no data
        raise FieldMissingError(
            f"The material {material.name!r} has no loss curves (mag.LossData): give them (ImportMatrixVal of the"
            " frequency, flux density and loss density), or the coefficients of the loss model (k_hy, k_ed...)"
        )
    return loss_data.get_data()


def fit_loss_coefficients(
    comp_loss_val: Callable[..., np.ndarray],
    parameters: list[float | None],
    loss_data: np.ndarray,
) -> list[float]:
    """Coefficients of a loss model, the ones not given fitted on the loss data of a material.

    Parameters
    ----------
    comp_loss_val : callable
        Loss density of the model, ``comp_loss_val(xdata, *coefficients)`` (xdata: frequency, flux density) [W/kg]
    parameters : list
        Coefficients of the model, None for the ones to fit
    loss_data : ndarray
        Loss data of the material: frequency [Hz], peak flux density [T] and loss density [W/kg] by row

    Returns
    -------
    coefficients : list of float
        Coefficients of the model, the given ones and the fitted ones
    """
    free_indices = [index for index, value in enumerate(parameters) if value is None]
    if not free_indices:
        return [float(value) for value in parameters]  # ty: ignore[invalid-argument-type]

    # Reuse the fit of the same data and fixed coefficients
    loss_data = np.asarray(loss_data, dtype=float)
    key = (
        getattr(comp_loss_val, "__qualname__", repr(comp_loss_val)),
        tuple(parameters),
        loss_data.shape,
        hashlib.blake2b(loss_data.tobytes(), digest_size=16).digest(),
    )
    if key not in _FIT_CACHE:
        _FIT_CACHE[key] = _fit(comp_loss_val, parameters, free_indices, loss_data)
        if len(_FIT_CACHE) > _FIT_CACHE_SIZE:
            del _FIT_CACHE[next(iter(_FIT_CACHE))]
    fitted = _FIT_CACHE[key]

    # Fill the free coefficients with the fitted ones
    coefficients = [float(value) if value is not None else 0.0 for value in parameters]
    for index, value in zip(free_indices, fitted, strict=True):
        coefficients[index] = value
    return coefficients


def _fit(
    comp_loss_val: Callable[..., np.ndarray],
    parameters: list[float | None],
    free_indices: list[int],
    loss_data: np.ndarray,
) -> tuple[float, ...]:
    """Fitted values of the free coefficients (positive, starting from 1)."""

    def comp_loss(xdata, *free_parameters):
        """Loss density with the free coefficients given."""
        fitted_parameters = list(parameters)
        for index, value in zip(free_indices, free_parameters, strict=True):
            fitted_parameters[index] = value
        return comp_loss_val(xdata, *fitted_parameters)

    # Fit the loss density on the frequency and flux density
    xdata = np.array([loss_data[0], loss_data[1]])
    ydata = np.array(loss_data[2])
    popt, _ = scipy_optimize.curve_fit(
        comp_loss,
        xdata,
        ydata,
        p0=np.ones(len(free_indices)),
        bounds=(np.zeros(len(free_indices)), np.full(len(free_indices), np.inf)),
    )
    return tuple(float(value) for value in popt)
