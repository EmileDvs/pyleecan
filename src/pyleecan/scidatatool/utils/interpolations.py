"""Interpolation of the values along an axis."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from pyleecan._core.lazy_modules import scipy_interpolate

if TYPE_CHECKING:
    pass


def get_common_base(
    values1: np.ndarray,
    values2: np.ndarray,
    is_extrap: bool = False,
    is_downsample: bool = False,
):
    """Returns a common base for vectors values1 and values2.

    Parameters
    ----------
    values1: ndarray
        values of the first axis
    values2: ndarray
        values of the second axis
    is_extrap: bool
        Boolean indicating if we want to keep the widest vector and extrapolate the other one
    is_downsample: bool
        Boolean indicating if we want to keep the smallest number of points and downsample the other one

    Returns
    -------
    list of the common axis values
    """
    if is_extrap:
        initial = min(values1[0], values2[0])
        final = max(values1[-1], values2[-1])
    else:
        initial = max(values1[0], values2[0])
        final = min(values1[-1], values2[-1])
    if is_downsample:
        number = min(
            len([i for i in values1 if i >= initial and i <= final]),
            len([i for i in values2 if i >= initial and i <= final]),
        )
    else:
        length1 = len([i for i in values1 if i >= initial and i <= final])
        length2 = len([i for i in values2 if i >= initial and i <= final])
        if length1 > length2:
            number = length1
            if initial not in values1:
                initial = values1[int(np.argmin(np.abs(values1 - initial))) + 1]
            if final not in values1:
                final = values1[int(np.argmin(np.abs(values1 - final))) - 1]
        else:
            number = length2
            if initial not in values2:
                initial = values2[int(np.argmin(np.abs(values2 - initial))) + 1]
            if final not in values2:
                final = values2[int(np.argmin(np.abs(values2 - final))) - 1]
    return np.linspace(initial, final, int(number), endpoint=True)


def get_interpolation(
    values: np.ndarray, axis_values: list, new_axis_values: list, index: int
):
    """Returns the interpolated field along one axis, given the new axis.

    Parameters
    ----------
    values: ndarray
        array of a field
    axis_values: list
        values of the original axis
    new_axis_values: list
        values of the new axis
    index : int
        index of the axis

    Returns
    -------
    ndarray of the interpolated field
    """
    if str(axis_values) == "whole":  # Whole axis -> no interpolation
        return values
    elif (
        len(new_axis_values) == 1
    ):  # Single point -> use argmin or None if out of bounds
        if new_axis_values[0] < min(axis_values) or new_axis_values[0] > max(
            axis_values
        ):
            new_shape = list(values.shape)
            new_shape[index] = 1
            new_values = np.zeros(tuple(new_shape), dtype=values.dtype)
            new_values[(slice(None),) * index] = None
            return new_values
        else:
            idx = np.argmin(np.abs(axis_values - new_axis_values[0]))
            return np.take(values, [idx], axis=index)
    elif len(axis_values) == len(new_axis_values) and np.all(
        np.isclose(axis_values, new_axis_values, rtol=1e-03)
    ):  # Same axes -> no interpolation
        return values
    elif np.isin(
        new_axis_values, axis_values
    ).all():  # New axis is subset -> no interpolation
        indice_take = np.where(np.isin(axis_values, new_axis_values))[0]

        return np.take(
            values,
            indice_take,
            axis=index,
        )

    else:
        f = scipy_interpolate.interp1d(
            axis_values, values, axis=index, fill_value="extrapolate"
        )
        return f(new_axis_values)


def get_interpolation_periodic(
    values: np.ndarray,
    axis_values: np.ndarray,
    new_axis_values: np.ndarray,
    index: int,
    method: str = "linear",
) -> np.ndarray:
    """Return a periodic field interpolated at new values of the axis taken modulo the period.

    The field along an axis sampled uniformly on one period, no extrapolation: after the last sample comes the first one
    of the next period.

    Parameters
    ----------
    values: ndarray
        array of a field
    axis_values: ndarray
        values of the axis on one period, uniform (increasing or decreasing), without the endpoint
    new_axis_values: ndarray
        values of the new axis, anywhere
    index : int
        index of the axis
    method : str
        "linear", or "fourier": the Fourier series of the samples (exact for a field without harmonics above half
        the sampling frequency); the values of the axis are taken as they are

    Returns
    -------
    ndarray of the interpolated field
    """
    axis_values = np.asarray(axis_values, dtype=float)
    new_axis_values = np.asarray(new_axis_values, dtype=float)

    # Single sample: the same value everywhere
    N = axis_values.size
    if N == 1:
        return np.take(values, np.zeros(new_axis_values.size, dtype=int), axis=index)

    # Position of the new values counted in samples (rounded when close to a sample)
    step = axis_values[1] - axis_values[0]
    position = (new_axis_values - axis_values[0]) / step
    rounded = np.round(position)
    position = np.where(np.isclose(position, rounded, atol=1e-6), rounded, position)

    # Sample below each new value (modulo the period) and position between it and the next one
    i0 = np.floor(position).astype(int)
    fraction = position - i0
    i0 = np.mod(i0, N)

    if np.all(fraction == 0):
        # New values on the samples: no interpolation
        if i0.size == N and np.all(i0 == np.arange(N)):
            return values
        return np.take(values, i0, axis=index)

    if method == "fourier":
        return _interp_fourier(values, position, index)

    # Linear interpolation between the sample below and the next one (the first after the last)
    shape = [1] * values.ndim
    shape[index] = -1
    v0 = np.take(values, i0, axis=index)
    v1 = np.take(values, np.mod(i0 + 1, N), axis=index)
    return v0 + fraction.reshape(shape) * (v1 - v0)


def get_interpolation_step(
    values: np.ndarray, axis_values: list, new_axis_values: list, index
):
    """Returns the interpolated field along one axis, given the new axis.

    Parameters
    ----------
    values: ndarray
        array of a field
    axis_values: list
        values of the original axis
    new_axis_values: list
        values of the new axis
    index : int
        Index of the axis

    Returns
    -------
    ndarray of the interpolated field
    """
    if str(axis_values) == "whole":  # Whole axis -> no interpolation
        return values
    # elif len(new_axis_values) == 1:  # Single point -> use argmin
    #     idx = argmin(np_abs(axis_values - new_axis_values[0]))
    #     return take(values, [idx])
    elif len(axis_values) == len(new_axis_values) and np.all(
        np.isclose(axis_values, new_axis_values, rtol=1e-03)
    ):  # Same axes -> no interpolation
        return values
    elif np.isin(
        new_axis_values, axis_values
    ).all():  # New axis is subset -> no interpolation
        values_slices = []
        indice_take = np.where(np.isin(axis_values, new_axis_values))[0]
        _, idx_start, count = np.unique(
            axis_values[indice_take], return_counts=True, return_index=True
        )
        if len(idx_start) > 0:
            for i, ii in enumerate(idx_start):
                values_slices.append(
                    np.take(values, indice_take[ii : ii + count[i]], axis=index).mean(
                        axis=index
                    )
                )
            return np.stack(values_slices, axis=index)
        else:
            return np.take(values, [], axis=index)

    else:
        new_shape = list(values.shape)
        new_shape[index] = len(new_axis_values)
        new_values = np.zeros(tuple(new_shape), dtype=values.dtype)
        if len(axis_values) == 1 or np.all(axis_values == axis_values[0]):
            for i in range(len(new_axis_values)):
                new_values[(slice(None),) * index + (i,)] = np.take(
                    values, 0, axis=index
                )
            return new_values
        else:
            for i in range(len(new_axis_values)):
                for j in range(len(axis_values) - 1):
                    if np.isclose(
                        new_axis_values[i], axis_values[j], rtol=1e-03
                    ) and np.isclose(
                        new_axis_values[i], axis_values[j + 1], rtol=1e-03
                    ):
                        new_values[(slice(None),) * index + (i,)] = (
                            np.take(values, j, axis=index)
                            + np.take(values, j + 1, axis=index)
                        ) / 2
                        break
                    elif (
                        new_axis_values[i] >= axis_values[j]
                        and new_axis_values[i] < axis_values[j + 1]
                        and not np.isclose(
                            new_axis_values[i], axis_values[j + 1], rtol=1e-03
                        )
                    ):
                        new_values[(slice(None),) * index + (i,)] = np.take(
                            values, j, axis=index
                        )
                        break
                    elif (
                        j == len(axis_values) - 2
                        and new_axis_values[i] == axis_values[j + 1]
                    ):
                        new_values[(slice(None),) * index + (i,)] = np.take(
                            values, j + 1, axis=index
                        )
                        break
                    else:
                        # Extrapolate for outer bounds
                        if new_axis_values[i] <= axis_values[0]:
                            new_values[(slice(None),) * index + (i,)] = np.take(
                                values, 0, axis=index
                            )
                        elif new_axis_values[i] >= axis_values[-1]:
                            new_values[(slice(None),) * index + (i,)] = np.take(
                                values, -1, axis=index
                            )
            return np.array(new_values)


def _interp_fourier(values: np.ndarray, position: np.ndarray, index: int) -> np.ndarray:
    """Values along an axis sampled uniformly on one period, at positions counted in samples.

    The real Fourier series of the samples (the term at half the sampling frequency as a cosine), equal to the samples
    at whole positions.
    """
    # Number of samples on the period
    N = values.shape[index]

    if np.iscomplexobj(values):
        # Complex field: the whole spectrum, the orders signed (the one at half the sampling frequency negative)
        spectrum = np.moveaxis(np.fft.fft(values, axis=index), index, 0)
        orders = np.fft.fftfreq(N, d=1 / N)
        phase = np.exp(2j * np.pi * np.outer(position, orders) / N) / N
        return np.moveaxis(np.tensordot(phase, spectrum, axes=(1, 0)), 0, index)

    # Spectrum of the samples (positive orders), the axis put first
    spectrum = np.moveaxis(np.fft.rfft(values, axis=index), index, 0)
    orders = np.arange(spectrum.shape[0])

    # Factors of the real series: 1 for the mean value, 2 for the other orders (the negative ones)
    factors = np.full(orders.size, 2.0)
    factors[0] = 1
    if N % 2 == 0:
        # Term at half the sampling frequency: its cosine only (real part)
        factors[-1] = 1

    # Sum of the series at the positions
    phase = np.exp(2j * np.pi * np.outer(position, orders) / N) * factors / N
    result = np.real(np.tensordot(phase, spectrum, axes=(1, 0)))

    # The axis put back in its place
    return np.moveaxis(result, 0, index)
